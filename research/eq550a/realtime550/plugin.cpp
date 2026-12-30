#include <juce_audio_utils/juce_audio_utils.h>
#include "engine.hpp"
#include <thread>
#include <atomic>
// Research build. Gate is deliberately not bypassed for a release artifact.
class ResearchEQ final: public juce::AudioProcessor {
 using Engine=circuit550::Engine;
 using Controls=circuit550::Controls;
 juce::AudioProcessorValueTreeState params;
 std::atomic<Engine*> pending{nullptr},retired{nullptr};
 Engine* active=nullptr;
 Engine* fading=nullptr;
 std::atomic<bool> stop{false},failed{false};
 std::thread worker;
 double fs=44100.;
 int nch=2,warmup=0,fade=0;
 std::array<std::vector<float>,2> work;
 static constexpr int fadeSamples=512;
 static juce::AudioProcessorValueTreeState::ParameterLayout layout(){
  using namespace juce;
  AudioProcessorValueTreeState::ParameterLayout p;
  StringArray gains={"-12","-9","-6","-4","-2","0","+2","+4","+6","+9","+12"};
  p.add(std::make_unique<AudioParameterChoice>(ParameterID{"lg",1},"Low gain (dB)",gains,5));
  p.add(std::make_unique<AudioParameterChoice>(ParameterID{"lf",1},"Low frequency (Hz)",StringArray{"50","100","200","300","400"},2));
  p.add(std::make_unique<AudioParameterChoice>(ParameterID{"mg",1},"Mid gain (dB)",gains,5));
  p.add(std::make_unique<AudioParameterChoice>(ParameterID{"mf",1},"Mid frequency (Hz)",StringArray{"400","800","1500","3000","5000"},2));
  p.add(std::make_unique<AudioParameterChoice>(ParameterID{"hg",1},"High gain (dB)",gains,5));
  p.add(std::make_unique<AudioParameterChoice>(ParameterID{"hf",1},"High frequency (Hz)",StringArray{"5000","7000","10000","12500","15000"},2));
  p.add(std::make_unique<AudioParameterBool>(ParameterID{"ls",1},"Low shelf",false));
  p.add(std::make_unique<AudioParameterBool>(ParameterID{"hs",1},"High shelf",false));
  p.add(std::make_unique<AudioParameterBool>(ParameterID{"bpf",1},"Bandpass",false));
  p.add(std::make_unique<AudioParameterBool>(ParameterID{"eq",1},"EQ in",true));
  p.add(std::make_unique<AudioParameterChoice>(ParameterID{"load",1},"Output load",StringArray{"600 ohm","10k ohm"},0));
  return p;
 }
 int get(const char* id){return int(params.getRawParameterValue(id)->load());}
 Controls read(){Controls c;c.lo=get("lg")+1;c.lf=get("lf");c.mid=get("mg")+1;c.mf=get("mf");c.hi=get("hg")+1;c.hf=get("hf");c.lowShelf=get("ls");c.highShelf=get("hs");c.filter=get("bpf");c.in=get("eq");c.load=get("load")?1e4:600.;return c;}
 static bool same(const Controls&a,const Controls&b){
  return a.lo==b.lo&&a.mid==b.mid&&a.hi==b.hi&&a.lf==b.lf&&a.mf==b.mf&&a.hf==b.hf&&a.lowShelf==b.lowShelf&&a.highShelf==b.highShelf&&a.filter==b.filter&&a.in==b.in&&a.load==b.load;
 }
 void cleanup(){
  stop=true;if(worker.joinable())worker.join();
  delete pending.exchange(nullptr);delete retired.exchange(nullptr);delete active;delete fading;active=fading=nullptr;
 }
 public:
 ResearchEQ():AudioProcessor(BusesProperties().withInput("Input",juce::AudioChannelSet::stereo(),true).withOutput("Output",juce::AudioChannelSet::stereo(),true)),params(*this,nullptr,"Parameters",layout()){}
 ~ResearchEQ()override{cleanup();}
 const juce::String getName()const override{return "Three Band EQ Research";}
 bool acceptsMidi()const override{return false;} bool producesMidi()const override{return false;} bool isMidiEffect()const override{return false;}
 double getTailLengthSeconds()const override{return 0.;}
 int getNumPrograms()override{return 1;}int getCurrentProgram()override{return 0;}void setCurrentProgram(int)override{}
 const juce::String getProgramName(int)override{return {};}void changeProgramName(int,const juce::String&)override{}
 bool hasEditor()const override{return true;}juce::AudioProcessorEditor* createEditor()override{return new juce::GenericAudioProcessorEditor(*this);}
 bool isBusesLayoutSupported(const BusesLayout& l)const override{
  auto s=l.getMainInputChannelSet();return (s==juce::AudioChannelSet::mono()||s==juce::AudioChannelSet::stereo())&&l.getMainOutputChannelSet()==s;
 }
 void prepareToPlay(double sr,int maximumBlock)override{
  cleanup();fs=sr;nch=getTotalNumInputChannels();for(auto& w:work)w.resize(static_cast<size_t>(maximumBlock));failed=false;stop=false;
  Controls initial=read();
  try{active=new Engine(fs,initial,nch);}catch(...){failed=true;}
  setLatencySamples(Engine::latency);fade=warmup=0;
  worker=std::thread([this,initial]() mutable {
   auto last=initial;
   while(!stop.load()){
    delete retired.exchange(nullptr);
    Controls c=read();
    if(!same(c,last)){
     try{auto e=std::make_unique<Engine>(fs,c,nch);delete pending.exchange(e.release());last=c;}
     catch(...){failed=true;last=c;}
    }
    std::this_thread::sleep_for(std::chrono::milliseconds(20));
   }
  });
 }
 void releaseResources()override{cleanup();}
 void processBlock(juce::AudioBuffer<float>& b,juce::MidiBuffer&)override{
  juce::ScopedNoDenormals noDenormals;
  if(!active){b.clear();return;}
  const int frames=b.getNumSamples(),n=std::min(nch,b.getNumChannels());
  if(fading==nullptr&&retired.load()==nullptr){
   if(auto* e=pending.exchange(nullptr)){fading=active;active=e;warmup=Engine::latency;fade=fadeSamples;failed=false;}
  }
  try{
   // Bound temporary size even for hosts providing larger blocks than requested.
   size_t pos=0;while(pos<size_t(frames)){
    int count=int(std::min(size_t(frames)-pos,work[0].size()));if(count<=0){b.clear();return;}
    float* data[2]={};float* before[2]={};
    for(int j=0;j<n;++j){data[j]=b.getWritePointer(j)+pos;before[j]=work[j].data();if(fading)std::copy_n(data[j],count,before[j]);}
    active->process(data,n,count);
    if(fading){fading->process(before,n,count);for(int k=0;k<count;++k){float mix=0.;if(warmup>0)--warmup;else {mix=1.f-float(fade)/fadeSamples;if(fade>0)--fade;}for(int j=0;j<n;++j)data[j][k]=before[j][k]+mix*(data[j][k]-before[j][k]);}
      if(warmup==0&&fade==0){retired.store(fading);fading=nullptr;}
    }
    pos+=count;
   }
  }catch(...){failed=true;b.clear();} // Explicit fail-silent; not a replacement signal path.
 }
 void getStateInformation(juce::MemoryBlock& dst)override{auto v=params.copyState();auto xml=v.createXml();copyXmlToBinary(*xml,dst);}
 void setStateInformation(const void* data,int n)override{if(auto x=getXmlFromBinary(data,n)){if(x->hasTagName(params.state.getType()))params.replaceState(juce::ValueTree::fromXml(*x));}}
};
juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter(){return new ResearchEQ();}

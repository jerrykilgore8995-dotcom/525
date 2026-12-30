#pragma once
#include "device.hpp"
#include "netlist.hpp"
#include <vector>
#include <sstream>
#include <regex>
#include <unordered_map>
#include <stdexcept>
#include <cctype>
namespace circuit550 {
struct Controls { int lo=6,mid=6,hi=6,lf=2,mf=2,hf=2;bool lowShelf=false,highShelf=false,filter=false,in=true;double load=600.;};
inline std::string lower(std::string s){for(char& c:s)c=char(std::tolower((unsigned char)c));return s;}
inline std::vector<std::string> split(const std::string& s){std::istringstream i(s);std::vector<std::string> r;for(std::string x;i>>x;)r.push_back(x);return r;}
inline double val(const std::string& s){size_t end=0;double v=std::stod(s,&end);auto t=s.substr(end);if(t.empty())return v;if(t=="meg")return v*1e6;if(t=="k")return v*1e3;if(t=="m")return v*1e-3;if(t=="u")return v*1e-6;if(t=="n")return v*1e-9;if(t=="p")return v*1e-12;if(t=="f")return v*1e-15;throw std::runtime_error("unknown suffix "+s);}
struct Raw { char type; std::string name;std::vector<int> nodes;double value=0;Card card;std::array<double,8> poly{};};
struct Sub {std::vector<std::string> ports;std::vector<std::string> lines;};
class Net {
 std::vector<std::string> top;
 std::unordered_map<std::string,Sub> subs;
 std::unordered_map<std::string,Card> cards;
 std::unordered_map<std::string,int> ids;
 std::vector<int> parent;
 int nid(const std::string& name){auto x=ids.find(name);if(x!=ids.end())return x->second;int k=int(parent.size());ids[name]=k;parent.push_back(k);names.push_back(name);return k;}
 int root(int i){while(parent[i]!=i){parent[i]=parent[parent[i]];i=parent[i];}return i;}
 void unite(int a,int b){a=root(a);b=root(b);if(a==b)return;if(a<b)parent[b]=a;else parent[a]=b;}
 void raw(char t,std::string n,std::vector<int> nodes,double v=0){elements.push_back({t,std::move(n),std::move(nodes),v});}
 void flatten(const std::vector<std::string>& lines,const std::unordered_map<std::string,int>& ports,const std::string& prefix,Controls c,bool main=false){
   auto node=[&](const std::string& s){if(s=="0")return 0;auto i=ports.find(s);if(i!=ports.end())return i->second;return nid(prefix+s);};
   for(std::string line:lines){
     auto w=split(line);if(w.empty())continue;auto name=w[0];char t=name[0];
     if(main){
       // Select literal original rotary wafers and wire contacts.
       if(name=="xs6a"||name=="xs6b"||name=="xs6c")w.back()=name.substr(1)+"_"+std::to_string(c.lo);
       if(name=="xs8a"||name=="xs8b"||name=="xs8c")w.back()=name.substr(1)+"_"+std::to_string(c.hi);
       if(name=="xs10a"||name=="xs10b")w.back()=name.substr(1)+"_"+std::to_string(c.mid);
       if(name=="xs7a"||name=="xs7b"||name=="xs7c")w.back()=name.substr(1)+"_"+std::to_string(c.lf);
       if(name=="xs9a"||name=="xs9b"||name=="xs9c")w.back()=name.substr(1)+"_"+std::to_string(c.hf);
       if(name=="xs11")w.back()="s11_"+std::to_string(c.mf);
       if(name=="xbpf"&&c.filter)w.back()="eq_bandpass_on";
       if(name=="vs5"&&c.highShelf)w[2]="hshw";
       if(name=="vs4"&&c.lowShelf)w[2]="lcr";
       if(name=="rs8deopen"&&c.hi!=6){unite(node("hbus"),node(c.hi<6?"a6out":"a1out"));continue;}
       if(name=="rs6deopen"&&c.lo!=6){unite(node("lbus"),node(c.lo<6?"a3out":"a5out"));continue;}
       if(name=="rs10cdopen"&&c.mid!=6){unite(node("mbus"),node(c.mid<6?"a4out":"fbout"));continue;}
       if(!c.in&&(name=="c38"||name=="vs1l"||name=="vs1m")){
          raw('r',name,{node(w[1]),0},1e12);continue;
       }
       if(name=="rload")w[3]=std::to_string(c.load);
     }
     if(t=='x'){
       if(w.back()=="eq_ap2503"){
         // actual quadrifilar transformer, exact physical branch incidence.
         int p=node(w[2]),core=nid(prefix+"xtf.corep"),w0=nid(prefix+"xtf.w0");raw('r',"rw0",{node(w[1]),w0},6.8);
         raw('l',"ll0",{w0,core},.25*(1-.9999));
         for(int j=0;j<3;++j){int wi=nid(prefix+"xtf.w"+std::to_string(j+1)),sa=node(w[3+2*j]),sb=node(w[4+2*j]);
           raw('r',"rw",{sa,wi},6.7);
           // branch volt = wi - secondary end - core + primary return
           raw('l',"ll",{wi,sb,core,p},.25*(1-.9999));
           raw('c',"cpa",{w0,wi},8.1e-9/6);raw('c',"cpb",{p,sb},8.1e-9/6);
         }
         raw('m',"core",{core,p});continue;
       }
       auto it=subs.find(w.back());if(it==subs.end())throw std::runtime_error("unknown subcircuit "+w.back());
       const auto& sub=it->second;if(w.size()!=sub.ports.size()+2)throw std::runtime_error("bad subckt "+line);
       std::unordered_map<std::string,int> bind;for(size_t k=0;k<sub.ports.size();++k)bind[sub.ports[k]]=node(w[k+1]);
       flatten(sub.lines,bind,prefix+name+".",c);continue;
     }
     if(t=='v'){if(name=="vin"||name=="vpos"||name=="vneg")continue;if(val(w[3])!=0)throw std::runtime_error("unexpected fixed source");unite(node(w[1]),node(w[2]));continue;}
     if(t=='q'){
       auto card=cards.at(w[4]);int cc=node(w[1]),bb=node(w[2]),ee=node(w[3]);
       auto series=[&](int n,const char* parm,const char* key){double v=card.get(parm);if(v<=0)return n;int m=nid(prefix+name+"."+key);seedAliases.emplace_back(m,n);raw('r',prefix+name+key,{n,m},v);return m;};
       cc=series(cc,"rc","c");bb=series(bb,"rb","b");ee=series(ee,"re","e");
       elements.push_back({'q',prefix+name,{bb,ee,cc},0,card});continue;
     }
     if(t=='d'){
       auto card=cards.at(w[3]);int a=node(w[1]),b=node(w[2]);
       if(card.get("rs")>0){int m=nid(prefix+name+".a");seedAliases.emplace_back(m,a);raw('r',prefix+name+"rs",{a,m},card.get("rs"));a=m;}
       elements.push_back({'d',prefix+name,{a,b},0,card});continue;
     }
     if(t=='c'&&w[3].rfind("q=",0)==0){
       Raw el{'p',prefix+name,{node(w[1]),node(w[2])}};
       std::regex co(R"regex(\(?([-+]?[0-9]+\.[0-9]+e[-+][0-9]+)\)?\*v\()regex");
       std::vector<double> coeff;for(std::sregex_iterator i(line.begin(),line.end(),co),e;i!=e;++i)coeff.push_back(std::stod((*i)[1]));
       if(coeff.size()!=4)throw std::runtime_error("charge polynomial parse "+line);
       for(int j=0;j<4;++j)el.poly[2*j+1]=coeff[j];elements.push_back(el);continue;
     }
     if(t=='r'||t=='c'||t=='l'){raw(t,prefix+name,{node(w[1]),node(w[2])},val(w[3]));continue;}
     throw std::runtime_error("unknown element "+line);
   }
 }
 public:
 std::vector<Raw> elements;
 std::vector<std::string> names;
 std::vector<int> map;
 std::vector<std::pair<int,int>> seedAliases;
 int count=0,output=0,drive=0;
 explicit Net(Controls c){
   nid("0");nid("src");nid("vpe");nid("vne");
   std::istringstream is(netlist);Sub* sub=nullptr;std::vector<std::string> lines;
   for(std::string l;std::getline(is,l);){l=lower(l);if(l.empty())continue;if(l[0]=='+'&&!lines.empty())lines.back()+=" "+l.substr(1);else lines.push_back(l);}
   std::regex par(R"regex(([a-z][a-z0-9]*)\s*=\s*([-+0-9.e]+[a-z]*))regex");
   for(auto l:lines){auto w=split(l);if(w.empty())continue;
     if(w[0]==".model"){Card k;k.pnp=w[2].rfind("pnp",0)==0;k.diode=w[2].rfind("d(",0)==0;for(std::sregex_iterator i(l.begin(),l.end(),par),e;i!=e;++i)k.p[(*i)[1]]=val((*i)[2]);cards[w[1]]=std::move(k);continue;}
     if(w[0]==".subckt"){sub=&subs[w[1]];sub->ports.assign(w.begin()+2,w.end());continue;}
     if(w[0]==".ends"){sub=nullptr;continue;}
     if(sub)sub->lines.push_back(l);else top.push_back(l);
   }
   flatten(top,{},"",c,true);
   map.resize(parent.size());std::unordered_map<int,int> unique;
   for(size_t i=0;i<parent.size();++i){int j=root(int(i));if(j<4)map[i]=-j-1;else {auto f=unique.find(j);if(f==unique.end())f=unique.emplace(j,count++).first;map[i]=f->second;}}
   for(auto& e:elements)for(int& i:e.nodes)i=map[i];
   output=map[nid("pin2")];drive=map[nid("drive")];
 }
};
}

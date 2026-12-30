#include "solver.hpp"
#include <iostream>
#include <fstream>
#include <iomanip>
int main(int argc,char**argv){
 try{
 double fs=argc>1?std::stod(argv[1]):176400.,freq=argc>2?std::stod(argv[2]):1000.,amp=argc>3?std::stod(argv[3]):1.737;
 circuit550::Controls controls;
 if(argc>4)controls.lo=std::stoi(argv[4]);
 if(argc>5)controls.mid=std::stoi(argv[5]);
 if(argc>6)controls.hi=std::stoi(argv[6]);
 if(argc>7)controls.lf=std::stoi(argv[7]);
 if(argc>8)controls.mf=std::stoi(argv[8]);
 if(argc>9)controls.hf=std::stoi(argv[9]);
 if(argc>10)controls.lowShelf=std::stoi(argv[10]);
 if(argc>11)controls.highShelf=std::stoi(argv[11]);
 if(argc>12)controls.filter=std::stoi(argv[12]);
 if(argc>13)controls.in=std::stoi(argv[13]);
 if(argc>14)controls.load=std::stod(argv[14]);
 circuit550::Circuit c(fs,controls);
 std::cout<<"nodes "<<c.nodeCount()<<" entries "<<c.matrixEntries()<<" Q "<<c.transistorCount()<<" D "<<c.diodeCount()<<std::endl;
 auto t0=std::chrono::steady_clock::now();c.prepare();
 std::cout<<"prepared drive "<<c.driveV()<<" B "<<c.flux()<<" sec "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-t0).count()<<std::endl;
 double duration=argc>15?std::stod(argv[15]):.05;
 int count=int(fs*duration);std::vector<double> y(count);int maxit=0;double it=0;auto a=std::chrono::steady_clock::now();
 for(int j=0;j<count;++j){double t=j/fs;double v=amp*std::sin(2*3.141592653589793*freq*t);y[j]=c.step(v);maxit=std::max(maxit,c.lastIterations());it+=c.lastIterations();}
 double sec=std::chrono::duration<double>(std::chrono::steady_clock::now()-a).count();
 std::cout<<"samples_per_second "<<count/sec<<" maxit "<<maxit<<" mean "<<it/count<<std::endl;
 std::ofstream f("trial.csv");f<<std::setprecision(15);
 for(int i=0;i<count;++i)f<<i/fs<<","<<y[i]<<"\n";
 }catch(std::exception const&e){std::cerr<<e.what()<<std::endl;return 1;}
}

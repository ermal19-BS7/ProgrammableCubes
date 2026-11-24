// Optimizuesi i zgjidhjeve per Programmable Cubes (ESA SpOC 3). Kompilim: g++ -O2 -o optimizer optimizer.cpp
#include <bits/stdc++.h>
// generated
static const int SURR0[24][3]={{-2,2,0},{-1,2,0},{0,2,0},{1,2,0},{2,2,0},{-2,1,0},{-1,1,0},{0,1,0},{1,1,0},{2,1,0},{-2,0,0},{-1,0,0},{1,0,0},{2,0,0},{-2,-1,0},{-1,-1,0},{0,-1,0},{1,-1,0},{2,-1,0},{-2,-2,0},{-1,-2,0},{0,-2,0},{1,-2,0},{2,-2,0}};
static const int SURR1[24][3]={{0,-2,2},{0,-1,2},{0,0,2},{0,1,2},{0,2,2},{0,-2,1},{0,-1,1},{0,0,1},{0,1,1},{0,2,1},{0,-2,0},{0,-1,0},{0,1,0},{0,2,0},{0,-2,-1},{0,-1,-1},{0,0,-1},{0,1,-1},{0,2,-1},{0,-2,-2},{0,-1,-2},{0,0,-2},{0,1,-2},{0,2,-2}};
static const int SURR2[24][3]={{-2,0,2},{-1,0,2},{0,0,2},{1,0,2},{2,0,2},{-2,0,1},{-1,0,1},{0,0,1},{1,0,1},{2,0,1},{-2,0,0},{-1,0,0},{1,0,0},{2,0,0},{-2,0,-1},{-1,0,-1},{0,0,-1},{1,0,-1},{2,0,-1},{-2,0,-2},{-1,0,-2},{0,0,-2},{1,0,-2},{2,0,-2}};
static const int NPAT=16;
static const int PATOCC[16][6]={{7,8,-1,-1,-1,-1},{6,11,-1,-1,-1,-1},{15,16,-1,-1,-1,-1},{12,17,-1,-1,-1,-1},{6,7,-1,-1,-1,-1},{11,15,-1,-1,-1,-1},{16,17,-1,-1,-1,-1},{8,12,-1,-1,-1,-1},{16,-1,-1,-1,-1,-1},{7,-1,-1,-1,-1,-1},{11,-1,-1,-1,-1,-1},{12,-1,-1,-1,-1,-1},{12,-1,-1,-1,-1,-1},{11,-1,-1,-1,-1,-1},{16,-1,-1,-1,-1,-1},{7,-1,-1,-1,-1,-1}};
static const int PATEMP[16][6]={{12,16,17,-1,-1,-1},{7,8,12,-1,-1,-1},{6,7,11,-1,-1,-1},{11,15,16,-1,-1,-1},{11,15,16,-1,-1,-1},{12,16,17,-1,-1,-1},{7,8,12,-1,-1,-1},{6,7,11,-1,-1,-1},{14,15,10,11,6,7},{8,9,12,13,16,17},{12,6,7,8,1,2},{11,15,16,17,21,22},{11,6,7,8,2,3},{12,15,16,17,20,21},{17,18,12,13,7,8},{5,6,10,11,15,16}};
static const int PATDIR[2][8]={{0,1,2,3,8,9,10,11},{4,5,6,7,12,13,14,15}};
static const int DISP[48][3]={{1,0,0},{0,1,0},{-1,0,0},{0,-1,0},{-1,0,0},{0,-1,0},{1,0,0},{0,1,0},{-1,-1,0},{1,1,0},{-1,1,0},{1,-1,0},{1,1,0},{-1,-1,0},{1,-1,0},{-1,1,0},{0,1,0},{0,0,1},{0,-1,0},{0,0,-1},{0,-1,0},{0,0,-1},{0,1,0},{0,0,1},{0,-1,-1},{0,1,1},{0,-1,1},{0,1,-1},{0,1,1},{0,-1,-1},{0,1,-1},{0,-1,1},{1,0,0},{0,0,1},{-1,0,0},{0,0,-1},{-1,0,0},{0,0,-1},{1,0,0},{0,0,1},{-1,0,-1},{1,0,1},{-1,0,1},{1,0,-1},{1,0,1},{-1,0,-1},{1,0,-1},{-1,0,1}};



using namespace std;
typedef array<int,3> P3;
static const int D6[6][3]={{1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{0,0,-1}};

struct Problem{
  int N,T,maxc; double F0;
  vector<P3> init,target; vector<int> itype,ttype;
  void load(const string&fn){
    ifstream f(fn); f>>N>>T>>maxc>>F0; init.resize(N);target.resize(N);itype.resize(N);ttype.resize(N);
    for(int i=0;i<N;i++) f>>init[i][0]>>init[i][1]>>init[i][2]>>itype[i];
    for(int i=0;i<N;i++) f>>target[i][0]>>target[i][1]>>target[i][2]>>ttype[i];
  }
};

struct Sim{
  int N; vector<P3> pos; 
  int lo[3],hi[3],dim[3]; vector<int16_t> g; vector<int> stamp; int cur=0;
  vector<int> stk;
  void init(const Problem&pb,int margin=14){
    N=pb.N; pos=pb.init;
    for(int a=0;a<3;a++){lo[a]=1e9;hi[a]=-1e9;}
    for(auto&v:pb.init)for(int a=0;a<3;a++){lo[a]=min(lo[a],v[a]);hi[a]=max(hi[a],v[a]);}
    for(auto&v:pb.target)for(int a=0;a<3;a++){lo[a]=min(lo[a],v[a]);hi[a]=max(hi[a],v[a]);}
    for(int a=0;a<3;a++){lo[a]-=margin;hi[a]+=margin;dim[a]=hi[a]-lo[a]+1;}
    g.assign((size_t)dim[0]*dim[1]*dim[2],-1); stamp.assign(g.size(),0);
    for(int i=0;i<N;i++) g[idx(pos[i])]=i;
  }
  inline bool inb(int x,int y,int z)const{return x>=lo[0]&&x<=hi[0]&&y>=lo[1]&&y<=hi[1]&&z>=lo[2]&&z<=hi[2];}
  inline size_t idx(const P3&p)const{return ((size_t)(p[0]-lo[0])*dim[1]+(p[1]-lo[1]))*dim[2]+(p[2]-lo[2]);}
  inline int at(int x,int y,int z)const{ if(!inb(x,y,z))return -1; return g[((size_t)(x-lo[0])*dim[1]+(y-lo[1]))*dim[2]+(z-lo[2])];}
  inline bool occ(int x,int y,int z)const{return at(x,y,z)>=0;}
  // does removing cube c keep ensemble connected
  bool connected_without(int c){
    const P3&p=pos[c]; int nb[6][3]; int nn=0;
    for(int d=0;d<6;d++){int x=p[0]+D6[d][0],y=p[1]+D6[d][1],z=p[2]+D6[d][2]; if(occ(x,y,z)){nb[nn][0]=x;nb[nn][1]=y;nb[nn][2]=z;nn++;}}
    if(nn<=1) return true;
    ++cur; stk.clear();
    size_t ci=idx(p); stamp[ci]=cur;
    // mark targets
    // BFS from nb[0]
    auto push=[&](int x,int y,int z){ if(!inb(x,y,z))return; size_t i=((size_t)(x-lo[0])*dim[1]+(y-lo[1]))*dim[2]+(z-lo[2]); if(g[i]<0||stamp[i]==cur)return; stamp[i]=cur; stk.push_back(x);stk.push_back(y);stk.push_back(z);};
    // need to count found neighbours: neighbour cells set
    int found=0;
    // mark neighbour cells with special flag via separate small check
    auto isnb=[&](int x,int y,int z){return abs(x-p[0])+abs(y-p[1])+abs(z-p[2])==1;};
    push(nb[0][0],nb[0][1],nb[0][2]); found=1;
    while(!stk.empty()){
      int z=stk.back();stk.pop_back();int y=stk.back();stk.pop_back();int x=stk.back();stk.pop_back();
      for(int d=0;d<6;d++){
        int a=x+D6[d][0],b=y+D6[d][1],cc=z+D6[d][2];
        if(!inb(a,b,cc))continue;
        size_t i=((size_t)(a-lo[0])*dim[1]+(b-lo[1]))*dim[2]+(cc-lo[2]);
        if(g[i]<0||stamp[i]==cur)continue;
        stamp[i]=cur; stk.push_back(a);stk.push_back(b);stk.push_back(cc);
        if(isnb(a,b,cc)){ if(++found==nn) return true; }
      }
    }
    return false;
  }
  // returns pattern index or -1, no apply
  int find_pattern(int c,int m)const{
    int ax=m>>1,dir=m&1; const P3&p=pos[c];
    const int (*S)[3]= ax==0?SURR0:(ax==1?SURR1:SURR2);
    for(int t=0;t<8;t++){
      int pi=PATDIR[dir][t]; bool ok=true;
      for(int k=0;k<6&&ok;k++){int s=PATOCC[pi][k]; if(s<0)break; if(!occ(p[0]+S[s][0],p[1]+S[s][1],p[2]+S[s][2]))ok=false;}
      if(!ok)continue;
      for(int k=0;k<6&&ok;k++){int s=PATEMP[pi][k]; if(s<0)break; if(occ(p[0]+S[s][0],p[1]+S[s][1],p[2]+S[s][2]))ok=false;}
      if(ok) return pi;
    }
    return -1;
  }
  bool move(int c,int m){
    if(!connected_without(c))return false;
    int pi=find_pattern(c,m); if(pi<0)return false;
    const int*d=DISP[(m>>1)*16+pi]; P3 q={pos[c][0]+d[0],pos[c][1]+d[1],pos[c][2]+d[2]};
    if(!inb(q[0],q[1],q[2]))return false;
    g[idx(pos[c])]=-1; pos[c]=q; g[idx(q)]=c; return true;
  }
  // legal without applying (for mobility)
  bool legal(int c,int m){
    if(find_pattern(c,m)<0)return false;
    return connected_without(c);
  }
};

// ---------------------------------------------------------------------------
// Optimizuesi: shkurton nje zgjidhje te vlefshme pa e prishur.
// Zgjidhja ndahet ne "run"-e: levizje te njepasnjeshme te te njejtit kub, nga
// pozicioni ku ndodhet deri te nje qelize goal. Nje run rindertohet me BFS
// (rruga me e shkurter ne ate moment). Kerkimi lokal provon:
//   1. zhvendosjen e nje run-i me heret ose me vone ne sekuence,
//   2. kembimin e destinacioneve te dy kubeve te te njejtit tip,
//   3. bashkimin e dy run-eve te te njejtit kub ne nje te vetem.
// Ndryshimi pranohet vetem nese zgjidhja mbetet e vlefshme dhe me e shkurter.
// ---------------------------------------------------------------------------
Problem pb; int N;
int MAXD=200, MAXST=50000, SPAN=60, SWSPAN=120, MSPAN=300, TSW=85, K=32;

static vector<int> vis; static int vcur=0; static vector<int> par_mv; static vector<size_t> par_cell;
void setpos(Sim&S,int c,const P3&p){S.g[S.idx(S.pos[c])]=-1;S.pos[c]=p;S.g[S.idx(p)]=c;}
P3 unidx(const Sim&S,size_t i){P3 p;p[2]=i%S.dim[2]+S.lo[2];i/=S.dim[2];p[1]=i%S.dim[1]+S.lo[1];i/=S.dim[1];p[0]=i+S.lo[0];return p;}
int lb(const P3&p,const P3&q){int dx=abs(p[0]-q[0]),dy=abs(p[1]-q[1]),dz=abs(p[2]-q[2]); return max(max(dx,max(dy,dz)),(dx+dy+dz+1)/2);}

// rruga me e shkurter e kubit c deri te goal, kubet e tjere te palevizshem
bool bfs(Sim&S,int c,const P3&goal,vector<int>&path){
  if(vis.size()!=S.g.size()){vis.assign(S.g.size(),0);par_mv.assign(S.g.size(),0);par_cell.assign(S.g.size(),0);}
  ++vcur; P3 st=S.pos[c]; size_t si=S.idx(st), gi=S.idx(goal); path.clear(); if(si==gi)return true;
  if(S.g[gi]>=0) return false;
  deque<pair<size_t,int>> dq; vis[si]=vcur; dq.push_back({si,0}); int cnt=0; bool found=false;
  while(!dq.empty()){ auto [ci,d]=dq.front(); dq.pop_front(); if(d>=MAXD||++cnt>MAXST)continue; P3 p=unidx(S,ci); setpos(S,c,p);
    for(int m=0;m<6;m++){ if(!S.move(c,m))continue; size_t qi=S.idx(S.pos[c]); setpos(S,c,p); if(vis[qi]==vcur)continue; vis[qi]=vcur; par_mv[qi]=m; par_cell[qi]=ci; if(qi==gi){found=true;break;} dq.push_back({qi,d+1}); }
    if(found)break; }
  setpos(S,c,st); if(!found)return false;
  size_t cur=gi; while(cur!=si){path.push_back(par_mv[cur]);cur=par_cell[cur];} reverse(path.begin(),path.end()); return true;
}

struct Run{int c; P3 goal; vector<int> path;};

// ekzekuton run-et R nga gjendja S; run-et ne force (dhe ato qe nuk vlejne me) rillogariten me BFS
bool decode(vector<Run>&R,Sim&S,const set<int>&force,long long&len){
  len=0;
  for(int i=0;i<(int)R.size();i++){ Run&r=R[i]; bool ok=false; P3 st=S.pos[r.c];
    if(!force.count(i)){ ok=true; for(int m:r.path) if(!S.move(r.c,m)){ok=false;break;} if(!ok||S.pos[r.c]!=r.goal){ setpos(S,r.c,st); ok=false; } }
    if(!ok){ vector<int> p; if(!bfs(S,r.c,r.goal,p)) return false; r.path=p; for(int m:p) S.move(r.c,m); }
    len+=r.path.size(); }
  return true;
}

int main(int argc,char**argv){
  if(argc<6){ fprintf(stderr,"perdorimi: optimizer problemi.txt hyrja.cmd dalja.cmd iteracione seed\n"); return 1; }
  pb.load(argv[1]); N=pb.N; long long iters=atoll(argv[4]); unsigned seed=atoi(argv[5]); mt19937 rng(seed);
  vector<pair<int,int>> cmds; { ifstream f(argv[2]); int c,m; while(f>>c>>m) cmds.push_back({c,m}); }
  vector<Run> runs; long long total=0;
  { Sim S; S.init(pb); size_t t=0; while(t<cmds.size()){ int c=cmds[t].first; Run r; r.c=c;
      while(t<cmds.size()&&cmds[t].first==c){ r.path.push_back(cmds[t].second); if(!S.move(c,cmds[t].second)){fprintf(stderr,"zgjidhja hyrese nuk eshte e vlefshme\n");return 1;} t++; }
      r.goal=S.pos[c]; runs.push_back(r); } }
  for(auto&r:runs) total+=r.path.size();
  int R=runs.size(); long long start=total;
  printf("fillimi: %lld komanda, %d run-e\n",total,R); fflush(stdout);

  // gjendjet e ruajtura cdo K run-e, qe nje ndryshim te mos kerkoje simulim nga fillimi
  vector<Sim> ck;
  auto rebuildFrom=[&](int lo){ int b=lo/K; Sim S; if(b==0||ck.empty()) { S.init(pb); b=0; } else S=ck[b]; ck.resize((R+K-1)/K);
    for(int i=b*K;i<R;i++){ if(i%K==0) ck[i/K]=S; for(int m:runs[i].path) S.move(runs[i].c,m);} };
  auto stateAt=[&](int i){ Sim S=ck[i/K]; for(int k=(i/K)*K;k<i;k++) for(int m:runs[k].path) S.move(runs[k].c,m); return S; };
  vector<char> isLast; vector<vector<int>> lastByType; vector<P3> startOf;
  auto recompute=[&](){ startOf.assign(R,P3{0,0,0}); vector<P3> cur=pb.init; for(int i=0;i<R;i++){ startOf[i]=cur[runs[i].c]; cur[runs[i].c]=runs[i].goal; }
    isLast.assign(R,0); lastByType.assign(pb.T,{}); vector<char> seen(N,0);
    for(int i=R-1;i>=0;i--) if(!seen[runs[i].c]){ seen[runs[i].c]=1; isLast[i]=1; lastByType[pb.itype[runs[i].c]].push_back(i);} };
  rebuildFrom(0); recompute();

  for(long long it=1;it<=iters;it++){
    if(it%5000==0){ printf("iteracioni %lld: %lld komanda\n",it,total); fflush(stdout); }
    vector<Run> C; int lo,hi; set<int> force; bool merge=false; int typ=rng()%4;
    if(typ==3 && (int)(rng()%100)<TSW){
      // kembim i destinacioneve qe i afron te dy kubet me destinacionin
      int i=rng()%R; if(!isLast[i])continue; int a=runs[i].c; vector<pair<int,int>> opts;
      for(int k:lastByType[pb.itype[a]]){ if(k==i)continue; int d=lb(startOf[i],runs[k].goal)+lb(startOf[k],runs[i].goal)-lb(startOf[i],runs[i].goal)-lb(startOf[k],runs[k].goal); if(d<0) opts.push_back({d,k}); }
      if(opts.empty())continue; sort(opts.begin(),opts.end()); int k=opts[rng()%min<size_t>(opts.size(),3)].second;
      lo=min(i,k); hi=max(i,k); C.assign(runs.begin()+lo,runs.begin()+hi+1); swap(C[i-lo].goal,C[k-lo].goal); force.insert(i-lo); force.insert(k-lo);
    } else if(typ==3){
      // bashkimi i dy run-eve te njepasnjeshme te te njejtit kub
      int i=rng()%R; int c=runs[i].c; int k=-1; for(int q=i+1;q<R&&q<=i+MSPAN;q++) if(runs[q].c==c){k=q;break;} if(k<0)continue;
      lo=i; hi=k; C.assign(runs.begin()+lo,runs.begin()+hi+1); merge=true; Run nr; nr.c=c; nr.goal=runs[k].goal;
      if(rng()%2==0){ C.erase(C.begin()+(k-lo)); C[0]=nr; force.insert(0); } else { C.erase(C.begin()); C.back()=nr; force.insert((int)C.size()-1); }
    } else if(typ<2){
      // zhvendosja e nje run-i ne kohe
      int i=rng()%R; int span=min(SPAN,max(2,R/(1+(int)(rng()%8)))); int j=i+(int)(rng()%(2*span+1))-span; j=max(0,min(R-1,j)); if(i==j)continue;
      bool bad=false; for(int k=min(i,j);k<=max(i,j);k++) if(k!=i&&runs[k].c==runs[i].c) bad=true; if(bad)continue;
      lo=min(i,j); hi=max(i,j); C.assign(runs.begin()+lo,runs.begin()+hi+1); Run r=C[i-lo]; C.erase(C.begin()+(i-lo)); C.insert(C.begin()+(j-lo),r); force.insert(j-lo);
    } else {
      // kembim i rastesishem i destinacioneve
      int i=rng()%R; if(!isLast[i])continue; const vector<int>&cand=lastByType[pb.itype[runs[i].c]]; if(cand.size()<2)continue;
      int k=cand[rng()%cand.size()]; if(k==i||abs(i-k)>SWSPAN)continue;
      lo=min(i,k); hi=max(i,k); C.assign(runs.begin()+lo,runs.begin()+hi+1); swap(C[i-lo].goal,C[k-lo].goal); force.insert(i-lo); force.insert(k-lo);
    }
    // pas run-it hi zenia e qelizave eshte e njejte si me pare, keshtu qe pjesa tjeter nuk ndryshon
    long long seg; Sim S=stateAt(lo); if(!decode(C,S,force,seg)) continue;
    long long old=0; for(int k=lo;k<=hi;k++) old+=runs[k].path.size(); long long nt=total-old+seg;
    if(merge){ if(nt<total){ runs.erase(runs.begin()+lo,runs.begin()+hi+1); runs.insert(runs.begin()+lo,C.begin(),C.end()); R=runs.size(); total=nt; rebuildFrom(lo); recompute(); } }
    else if(nt<total || (nt==total && rng()%4==0)){ for(int k=lo;k<=hi;k++) runs[k]=C[k-lo]; total=nt; rebuildFrom(lo); recompute(); }
  }

  Sim S; S.init(pb); FILE*f=fopen(argv[3],"w");
  for(auto&r:runs) for(int m:r.path){ if(!S.move(r.c,m)){fprintf(stderr,"GABIM: zgjidhja nuk eshte e vlefshme\n");return 1;} fprintf(f,"%d %d\n",r.c,m);} fclose(f);
  printf("RESULT %lld -> %lld komanda\n",start,total);
}

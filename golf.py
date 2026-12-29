from numpy import *
import sys
f=__loader__.get_data(__file__[:-2]+'bin')
R=frombuffer
w=R(f,'<f',263)
c=R(f,'<h',40,1052).reshape(20,2)/1e4
i,j=triu_indices(21)
m=zeros((2,21,21),int)
m[:,i,j]=m[:,j,i]=R(f,'b',462,1132).reshape(2,-1)
A,S=m
M=maximum
L=lambda x:sum(x*x,-1)**.5
U=lambda x:x/L(x)[:,None]
def E(p):
 r={}
 for l in open(p):
  if l[:4]=='ATOM':r.setdefault(l[17:27],{})[l[12:16].strip()]=[float(l[k:k+8])for k in(30,38,46)]
 n,a,o,b=[array([v.get(k,[nan]*3)for v in r.values()])for k in 'N CA C CB'.split()]
 n-=a;b-=a;u=U(o-a);v=U(n)+u/3
 b=where(isnan(b),-.5112*(u+sqrt(2)*U(v)+sqrt(6)*U(cross(u,v))),b)
 x=(a+2*cross(b,U(cross(b,n))))[1:-1]
 d=L(x[:,None]-x);fill_diagonal(d,inf)
 j=d.argmin(1);k=j-arange(len(j))
 u=U(diff(a,axis=0));v=u[1:];u=u[:-1]
 a=a[1:-1];d=a[j]-a
 t=array([u,v,u[j],v[j],U(d)])
 z=c_[sum(t[[0,2,0,2,0,1,0]]*t[[1,3,4,4,3,2,2]],2).T,L(d),k.clip(-4,4),sign(k)*log1p(abs(k))].astype('f')
 for h in w[:220].reshape(2,11,10):z=M(0,z@h[:10]+h[10])
 s=L((z@w[220:240].reshape(10,2)+w[240:242])[:,None]-c).argmin(1)
 return array([['ALA CYS ASP GLU PHE GLY HIS ILE LYS LEU MET ASN PRO GLN ARG SER THR VAL TRP TYR UNK'.split().index(i[:3])for i in r],r_[2,s,2]])
def B(x):
 i=arange(len(x));d=i-i[:,None];g=(d>=-20)&(d<20)
 return w[242+x]+(A[x,x]-(A[x[:,None],x]*g).sum(1))/g.sum(1)
def F(q,t):
 a,b=q;x,y=t
 z=A[a[:,None],x]+S[b[:,None],y]+(rint(B(a))+rint(B(b)/2))[:,None]
 i=arange(len(x));h=f=i*0
 for r in z:
  f=M(f-1,h-10);h=M(M(f,0),r+r_[0,h[:-1]])
  r[:]=h=M(h,M.accumulate(h+i)-i-9)
 return int(z.max())
def score(q,t):return F(q,t)-F(q[:,::-1],t)
if __name__=='__main__':
 q=E(sys.argv[1])
 for s,p in sorted((-score(q,E(p)),p)for p in sys.argv[2:]):print(-s,p)

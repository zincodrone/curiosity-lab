import numpy as np,sys
print(sys.version.split()[0],np.__version__)
r=np.random.default_rng(291233);n=200;M=20000
t=np.arange(n);I=np.eye(n)
A=.25*np.exp(-abs(t[:,None]-t)/50);W=.05**2*(np.minimum.outer(t,t)+1)
S=[I,I,I+A,I+W];L=[np.linalg.cholesky(s) for s in S]
def ll(x,s,l):
    z=np.linalg.solve(l,x.T);return -.5*(z**2).sum(0)-np.log(np.diag(l)).sum()
C=[];ok=0;br=0
for k in range(4):
    x=r.standard_normal((M,n))@L[k].T
    if k==1:x+=.5*r.choice([-1,1],M)[:,None]
    x=np.round(x,2)
    v=np.array([ll(x,I,I),np.logaddexp(ll(x-.5,I,I),ll(x+.5,I,I))-np.log(2),ll(x,S[2],L[2]),ll(x,S[3],L[3])])
    p=np.exp(v-v.max(0));p/=p.sum(0)
    C.append(np.bincount(p.argmax(0),minlength=4)/M);br+=((p-np.eye(4)[k][:,None])**2).sum(0).mean()/4
print(np.round(C,3),np.trace(C)/4,br)

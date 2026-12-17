import bpy
import numpy as np
from pathlib import Path
from tempfile import TemporaryDirectory

N=512
y,x=np.mgrid[0:N,0:N].astype('float32')/N
def field(rng,side):
    A=rng.random((side,side),dtype='float32')
    X=x*side;Y=y*side;i=X.astype(int);j=Y.astype(int)
    u=X-i;v=Y-j;u=u*u*(3-2*u);v=v*v*(3-2*v)
    return ((1-u)*((1-v)*A[j,i]+v*A[(j+1)%side,i])+u*((1-v)*A[j,(i+1)%side]+v*A[(j+1)%side,(i+1)%side])).astype('float32')
def save(path,c):
    h,w,_=c.shape
    im=bpy.data.images.new(path.stem,width=w,height=h,alpha=False)
    im.colorspace_settings.name='Non-Color'
    rgba=np.ones((h,w,4),'f');rgba[:,:,:3]=c
    im.pixels.foreach_set(rgba.ravel());im.file_format='JPEG'
    im.filepath_raw=str(path);im.save()
def texture(name,nr,nc,seed):
    r=np.random.default_rng(seed)
    f=lambda n:field(r,n)-.5
    cloud,grain,dust,pit=f(7),f(54),f(183),f(381)
    xx=(x+(.19/nc)*f(nc)+.004*grain+.0016*dust)%1
    yy=(y+(.25/nr)*f(nr)+.005*f(48)+.0016*f(155))%1
    def cuts(n):
        z=r.uniform(.60,1.40,n).cumsum()
        return np.r_[0,z/z[-1]]
    rows=cuts(nr)
    row=np.searchsorted(rows,yy,'right')-1
    dy=np.minimum(yy-rows[row],rows[row+1]-yy)*N
    dx=np.zeros_like(x);tone=dx.copy();warm=dx.copy();count=0
    for i in range(nr):
        m=row==i
        n=nc+r.integers(-1,2);count+=n
        t=(xx[m]+r.random())%1
        edges=cuts(n)
        j=np.searchsorted(edges,t,'right')-1
        dx[m]=N*np.minimum(t-edges[j],edges[j+1]-t)
        tone[m]=r.uniform(-18,18,n)[j];warm[m]=r.uniform(-11,11,n)[j]
    clip=lambda a:np.clip(a,0,1)
    wear=clip(.43+.83*f(18)+.58*grain+.41*dust)
    radius=1.1+wear*5
    d=radius-np.hypot(np.maximum(radius-dx,0),np.maximum(radius-dy,0))
    face=clip((d-.06-.48*wear)/(.81+wear))
    face=face**2*(3-2*face)
    shade=24*cloud+37*f(22)+38*grain+28*dust+20*pit
    fleck=clip((f(81)+.6*dust+.6*grain-.31)*5)
    scuff=clip((f(31)+.55*grain+.4*dust-.21)*4)
    chip=clip((f(110)+.45*grain+.55*dust-.18)*5)*clip((4-d)/3)
    val=shade+tone+scuff*24-fleck*26-10*chip+13*np.exp(-((d-2)/.88)**2)*wear
    rock=np.array([149,136,124])+val[:,:,None]+(warm+11*f(13))[:,:,None]*[1,.15,-1.08]
    fill=clip(.22+.95*f(14)+.6*grain+.52*dust)
    joint=np.array([100,89,76])+(shade*.53+45*fill+9*wear)[:,:,None]
    col=joint+(rock-joint)*face[:,:,None]
    col=np.clip(col+(136-(col@np.array([.299,.587,.114])).mean()),68,219)/255
    for axis in (0,1):
        diff=abs(col[:,:,1]-np.roll(col[:,:,1],1,axis)).mean(axis=1-axis)
        k=16*np.argmin(abs(diff[::16]-diff.mean()*.88))
        col=np.roll(col,-k,axis)
    with TemporaryDirectory() as tmp:
        jpg=Path(tmp)/(name+'.jpg')
        save(jpg,col)
        return jpg.read_bytes()


# Reproduce in memory and compare with both supplied OZJ files.
prefix = bytes.fromhex('ffd8ffe000104a46494600010201004800480000ffed')
for name, rows, cols, seed, suffix in [
    ('TileGround02', 14, 9, 401, '1050'),
    ('TileGround03', 25, 17, 402, '182c'),
]:
    raw = prefix + bytes.fromhex(suffix) + texture(name, rows, cols, seed)
    if raw != (Path(__file__).parent / 'Data' / 'World1' / (name+'.OZJ')).read_bytes():
        raise ValueError(name + ' reproduction mismatch')
    print(name, 'byte-identical', len(raw))

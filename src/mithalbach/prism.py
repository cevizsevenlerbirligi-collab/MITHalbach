"""Uniformly magnetized rectangular-prism field via magnetic surface charge."""
from __future__ import annotations
import numpy as np
from .dipole import MU0

def _rotation_matrix(value):
    if value is None: return np.eye(3)
    r=np.asarray(value,dtype=float)
    if r.shape!=(3,3) or not np.all(np.isfinite(r)): raise ValueError("rotation must be finite 3x3")
    if not np.allclose(r.T@r,np.eye(3),atol=1e-8) or not np.isclose(np.linalg.det(r),1.,atol=1e-8):
        raise ValueError("rotation must be proper orthonormal")
    return r

def field(points_global_m,center_global_m,dimensions_m,magnetization_global_Am,
          rotation_global_from_local=None,order=24):
    """B [T]; dimensions are full side lengths in local x,y,z axes.

    Six-face magnetic surface-charge integration with Gauss-Legendre quadrature.
    Assumes uniform magnetization; this is numerical, not a closed-form solution.
    """
    p=np.asarray(points_global_m,dtype=float); c=np.asarray(center_global_m,dtype=float)
    d=np.asarray(dimensions_m,dtype=float); mg=np.asarray(magnetization_global_Am,dtype=float)
    if p.ndim!=2 or p.shape[1]!=3 or not np.all(np.isfinite(p)): raise ValueError("points must be finite (N,3)")
    if c.shape!=(3,) or not np.all(np.isfinite(c)): raise ValueError("center must be finite (3,)")
    if d.shape!=(3,) or not np.all(np.isfinite(d)) or np.any(d<=0): raise ValueError("dimensions must be positive (3,)")
    if mg.shape!=(3,) or not np.all(np.isfinite(mg)): raise ValueError("magnetization must be finite (3,)")
    if not isinstance(order,int) or order<4: raise ValueError("order must be integer >= 4")
    rot=_rotation_matrix(rotation_global_from_local)
    pl=(p-c)@rot; m=rot.T@mg; half=d/2
    # Keep surface classification scale-aware for micro/nano-scale geometry.
    tol=64.0*np.finfo(float).eps*float(np.max(d))
    within=np.all(np.abs(pl)<=half[None,:]+tol,axis=1)
    onface=within & np.any(np.isclose(np.abs(pl),half[None,:],rtol=0,atol=tol),axis=1)
    if np.any(onface): raise ValueError("field evaluation on prism face is unsupported")
    nodes,weights=np.polynomial.legendre.leggauss(order); h=np.zeros((len(p),3))
    for axis in range(3):
        other=[k for k in range(3) if k!=axis]
        u=nodes*half[other[0]]; v=nodes*half[other[1]]
        wu=weights*half[other[0]]; wv=weights*half[other[1]]
        uu,vv=np.meshgrid(u,v,indexing="ij"); aw=np.outer(wu,wv).reshape(-1)
        for sign in (-1.,1.):
            sigma=sign*m[axis]
            if sigma==0: continue
            src=np.zeros((len(aw),3)); src[:,axis]=sign*half[axis]
            src[:,other[0]]=uu.reshape(-1); src[:,other[1]]=vv.reshape(-1)
            dr=pl[:,None,:]-src[None,:,:]; r2=np.sum(dr*dr,axis=2)
            kernel=dr/(r2[:,:,None]**1.5)
            h+=sigma/(4*np.pi)*np.einsum("q,nqk->nk",aw,kernel,optimize=True)
    inside=np.all(np.abs(pl)<half[None,:],axis=1)
    bl=MU0*h; bl[inside]+=MU0*m[None,:]
    return bl@rot.T

def convergence_report(points_global_m,center_global_m,dimensions_m,magnetization_global_Am,
                       orders=(8,12,16,24,32),rotation_global_from_local=None):
    if len(orders)<2 or any(not isinstance(n,int) or n<4 for n in orders): raise ValueError("need >=2 orders, each >=4")
    if tuple(sorted(set(orders)))!=tuple(orders): raise ValueError("orders must increase uniquely")
    vals=[field(points_global_m,center_global_m,dimensions_m,magnetization_global_Am,
                rotation_global_from_local,n) for n in orders]
    out=[]
    for i in range(1,len(vals)):
        delta=vals[i]-vals[i-1]
        out.append({"from_order":orders[i-1],"to_order":orders[i],
          "max_abs_component_change_T":float(np.max(np.abs(delta))),
          "rms_vector_change_T":float(np.sqrt(np.mean(np.sum(delta*delta,axis=1))))})
    return {"orders":list(orders),"comparisons":out,
            "note":"Convergence is point/geometry dependent; declare a tolerance."}

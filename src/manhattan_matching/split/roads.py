import hashlib, collections
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components,dijkstra
from common import *
def geometry():
    import geopandas as gp
    path=next(Path('data/raw/geography/f6').glob('*.zip')).resolve()
    g=gp.read_file('/vsizip/'+str(path)+'/taxi_zones/taxi_zones.shp')
    return g[g.LocationID.isin(zones)].dissolve(by='LocationID').geometry.make_valid()
def build():
    import shapely as sh
    from pyproj import Transformer
    guard()
    path=D.parent/'external/split-cscl/manhattan.json'
    assert hashlib.sha256(path.read_bytes()).hexdigest()=='7b11c61f432fe3072ce7cbdeda70e0932595b5af9179167a013b71b0098a0bf7'
    tr=Transformer.from_crs(4326,2263,always_xy=True)
    nodes={}; edges=[]; lines=[]; names=[]; dirs=[]; types=[]; ids=[]
    for x in json.loads(path.read_text()):
        dr=x['trafdir']; typ=int(x['rw_type'])
        if dr not in ('FT','TF','TW') or typ not in (1,2,3,4,9) or x['status']!='2': continue
        line=sh.line_merge(sh.geometry.shape(x['the_geom']),directed=True)
        if line.geom_type!='LineString': continue
        coords=list(line.coords)
        def node(p,end):
            key=(*p,x.get(end+'_level_code'))
            return nodes.setdefault(key,len(nodes))
        u=node(coords[0],'from'); v=node(coords[-1],'to')
        lines.append(sh.LineString(list(zip(*tr.transform(*zip(*coords))))))
        names.append(' '.join(x.get('full_street_name','').split()))
        dirs.append(dr); types.append(typ); ids.append(int(x['physicalid']))
        if dr!='TF': edges.append((u,v,len(lines)-1,1))
        if dr!='FT': edges.append((v,u,len(lines)-1,-1))
    def component(uv):
        graph=csr_matrix((np.ones(len(uv)),uv.T),shape=(uv.max()+1,)*2)
        _,lab=connected_components(graph,connection='strong')
        return lab==np.bincount(lab).argmax()
    edges=np.array(edges); keep=component(edges[:,:2])
    coords,flat=np.unique(np.array([p[:2] for p in nodes]),axis=0,return_inverse=True)
    flatkeep=component(flat[edges[:,:2]])
    lost=flatkeep[flat]&~keep
    examples=collections.Counter(names[s] for u,v,s,_ in edges if lost[u] or lost[v])
    info=dict(nodes=len(nodes),edges=len(edges),scc=keep.sum(),flat=flatkeep.sum(),lost=lost.sum(),lost_roads=examples.most_common(20),
              levels=collections.Counter(p[2] for p,i in nodes.items() if lost[i]))
    print(info,flush=True)
    u,v,s,d=edges[keep[edges[:,:2]].all(1)].T
    reindex=keep.cumsum()-1
    u=reindex[u]; v=reindex[v]
    xy=np.array(tr.transform(*coords.T)).T[flat][keep]
    names=np.array(names)[s]; types=np.array(types)[s]
    for name in ['5 AVE','MADISON AVE','E 34 ST','W 34 ST','E 42 ST','W 42 ST']:
        k=(names==name)&(xy[u,1]>210000)&(xy[u,1]<219000)
        info[name]=[int(k.sum()),int((xy[v[k],1]>xy[u[k],1]).sum()),int((np.array(dirs)[s[k]]=='TW').sum())]
    print(info,flush=True)
    lines=np.array(lines)
    dist=sh.length(lines)[s]*.30480061
    cost=dist/np.choose(types,[1,1,1.8,1.4,1.4,1,1,1,1,1.2])
    assert all(dist>0)
    street=np.unique(s[types==1])
    tree=sh.STRtree(lines[street])
    pieces=[]; geoms=geometry()
    for z,poly in geoms.items():
        for i in street[tree.query(poly,predicate='intersects')]:
            for part in sh.get_parts(poly.intersection(lines[i])):
                if part.length<.1 or part.geom_type!='LineString': continue
                a,b=sorted(lines[i].project(sh.Point(p),normalized=True) for p in [part.coords[0],part.coords[-1]])
                if b>a: pieces.append((z,i,a,b,part.length))
    assert set(zones)==set(p[0] for p in pieces)
    np.savez(D/'network.npz',u=u,v=v,s=s,d=d,dist=dist,cost=cost,xy=xy,pieces=pieces,ids=np.array(ids)[s],names=names,dirs=np.array(dirs)[s])
    (D/'lines.json').write_text(json.dumps([list(x.coords) for x in lines]))
    for key,w in [('meters',dist),('cost',cost)]:
        order=np.argsort(w)
        j=order[np.unique((u*len(xy)+v)[order],return_index=True)[1]]
        graph=csr_matrix((w[j],(u[j],v[j])),shape=(len(xy),)*2)
        mat=np.lib.format.open_memmap(D/(key+'.npy'),'w+',np.float32,graph.shape)
        for i in range(0,len(xy),200): mat[i:i+200]=dijkstra(graph,indices=np.arange(i,min(i+200,len(xy))))
        mat.flush(); del mat
    save('roads.json',info)
if __name__=='__main__': build()

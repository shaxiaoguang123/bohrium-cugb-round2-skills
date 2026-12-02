"""Choose straight or orthogonal display-space routes around measured entity glyphs."""

from math import dist

def touches(a,b,r):
    lo,hi=0.,1.
    for start,stop,minimum,maximum in zip(a,b,r[:2],r[2:]):
        delta=stop-start
        if abs(delta)<1e-9:
            if not minimum<=start<=maximum:return False
        else:
            low,high=sorted(((minimum-start)/delta,(maximum-start)/delta))
            lo=max(lo,low);hi=min(hi,high)
            if lo>hi:return False
    return True

def overlap(a,b,c,d):
    """Length of shared track; isolated crossings are not overlaps."""
    for i in (0,1):
        j=1-i
        if abs(a[i]-b[i])<.1 and abs(c[i]-d[i])<.1 and abs(a[i]-c[i])<3:
            return max(0,min(max(a[j],b[j]),max(c[j],d[j]))-max(min(a[j],b[j]),min(c[j],d[j])))
    return 0

def collision(r,b):
    return r[0]<b[2] and b[0]<r[2] and r[1]<b[3] and b[1]<r[3]

class RoutedEdges:
    def __init__(self,ax,labels,bounds):
        self.ax=ax
        renderer=ax.figure.canvas.get_renderer()
        self.boxes={i:tuple(t.get_bbox_patch().get_window_extent(renderer).extents) for i,t in labels.items()}
        self.bounds=tuple(ax.transData.transform(bounds).ravel())
        self.tracks=[];self.badges=[]

    def route(self,e):
        src,dst=e["from"],e["to"];rs,rt=self.boxes[src],self.boxes[dst]
        ctr=lambda r: ((r[0]+r[2])/2,(r[1]+r[3])/2)
        a,b=ctr(rs),ctr(rt)
        def port(r,to):
            x,y=ctr(r);dx,dy=to[0]-x,to[1]-y
            if abs(dx)+abs(dy)<.001:return (r[2],y)
            t=1/max(abs(2*dx/(r[2]-r[0])),abs(2*dy/(r[3]-r[1])))
            return (x+t*dx,y+t*dy)
        paths=[]
        if src!=dst:paths.append([port(rs,b),port(rt,a)])
        for axis in (0,1):
            other=1-axis
            for direction in (-1,1):
                face=axis if direction<0 else axis+2
                for r in self.boxes.values():
                    for gap in (11,24):
                        lane=r[face]+direction*gap
                        if not self.bounds[axis]+3<lane<self.bounds[axis+2]-3:continue
                        if rs[axis]-3<lane<rs[axis+2]+3 or rt[axis]-3<lane<rt[axis+2]+3:continue
                        u=list(a);v=list(b)
                        u[axis]=rs[axis if lane<a[axis] else axis+2]
                        v[axis]=rt[axis if lane<b[axis] else axis+2]
                        if src==dst:
                            delta=(rs[other+2]-rs[other])*.24
                            u[other]+=delta;v[other]-=delta
                        m=u.copy();n=v.copy();m[axis]=n[axis]=lane
                        if dist(m,n)<1:continue
                        paths.append([tuple(u),tuple(m),tuple(n),tuple(v)])
        if not paths:raise ValueError("no route for "+e["id"]+"; re-space entities")
        def score(path):
            segs=list(zip(path,path[1:]));blocked=set()
            for k,r in self.boxes.items():
                for i,(u,v) in enumerate(segs):
                    if (k==src and i==0) or (k==dst and i==len(segs)-1):continue
                    pad=2
                    if touches(u,v,(r[0]-pad,r[1]-pad,r[2]+pad,r[3]+pad)):blocked.add(k)
            shared=sum(overlap(u,v,c,d) for u,v in segs for c,d in self.tracks)
            return len(blocked),shared*.85+sum(dist(u,v) for u,v in segs)+9*(len(segs)-1),sorted(blocked)
        path=min(paths,key=lambda path:score(path)[:2]);blocked=score(path)[2];segments=list(zip(path,path[1:]))
        self.tracks+=segments
        def badge_score(point):
            x,y=point;r=(x-10,y-7,x+10,y+7)
            return (sum(collision(r,b) for b in [*self.boxes.values(),*self.badges])+
                    int(x-10<self.bounds[0] or x+10>self.bounds[2] or y-7<self.bounds[1] or y+7>self.bounds[3]))
        choices=[]
        for u,v in sorted(segments,key=lambda seg:-dist(*seg)):
            length=dist(u,v)
            if length<1:continue
            nx,ny=(u[1]-v[1])/length,(v[0]-u[0])/length
            for t in (.5,.32,.68):
                for offset in (9,-9,17,-17):
                    choices.append((u[0]+t*(v[0]-u[0])+offset*nx,u[1]+t*(v[1]-u[1])+offset*ny))
        badge=min(choices,key=badge_score);issue=badge_score(badge)
        self.badges.append((badge[0]-10,badge[1]-7,badge[0]+10,badge[1]+7))
        # Keep a perpendicular inhibition bar visible just outside the target's border.
        for end,near in ((0,1),(-1,-2)):
            u,v=path[end],path[near];length=dist(u,v)
            if length:
                t=min(4./length,.22)
                path[end]=(u[0]+t*(v[0]-u[0]),u[1]+t*(v[1]-u[1]))
        inv=self.ax.transData.inverted()
        return inv.transform(path),inv.transform(badge),blocked,bool(issue)

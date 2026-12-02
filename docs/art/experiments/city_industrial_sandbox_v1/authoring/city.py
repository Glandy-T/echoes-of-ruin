"""Author the metric basin relief and the repeatable lower-city building fields."""
import math
import random


def rect(x, y, w, d):
    return [[x, y], [x+w, y], [x+w, y+d], [x, y+d]]


def inside(x, y, poly):
    result = False
    for a, b in zip(poly, poly[1:] + poly[:1]):
        if (a[1] > y) != (b[1] > y):
            if x < (b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:
                result = not result
    return result


def build_city(gate_x):
    rng = random.Random(248)
    count = 72
    # Independent, offset landforms; the rim is wider in the north and west.
    angles = [i*math.tau/count for i in range(count)]
    def ring(rx, ry, cx, cy, phase):
        out = []
        for t in angles:
            f = 1+.055*math.sin(3*t+phase)+.04*math.cos(5*t-phase)+.025*math.sin(8*t+.3)
            out.append([round(cx+rx*f*math.cos(t)), round(cy+ry*f*math.sin(t))])
        return out
    outer = ring(146000,121000,-3500,8000,.6)
    low = ring(119000,97400,-1500,6300,1.3)
    center = [7200,14500]
    foot = ring(27300,20600,*center,.2)
    shoulder = ring(22400,15500,7000,15300,.4)
    top = ring(15800,10600,3800,16400,.5)
    meshes, zones, lines, boxes, markers = [], [], [], [], []

    def surface(key, name, rim, colors, elevations):
        # Closed shoulder strips and top polygon; no synthetic full-city wall.
        vs = [[x,y,round(z)] for path,zs in zip(rim,elevations) for (x,y),z in zip(path,zs)]
        n = len(rim[0])
        faces, inks = [], []
        for j in range(1,len(rim)):
            for i in range(n):
                a,b=(j-1)*n+i,(j-1)*n+(i+1)%n
                faces.extend([[a,b,b+n],[a,b+n,a+n]])
                inks.extend([colors[j-1],colors[j-1]])
        vs.append([round(sum(p[0] for p in rim[-1])/n),round(sum(p[1] for p in rim[-1])/n),round(sum(elevations[-1])/n)])
        for i in range(n):
            faces.append([(len(rim)-1)*n+i,(len(rim)-1)*n+(i+1)%n,len(vs)-1])
            inks.append(colors[-1])
        meshes.append(dict(id=key,name=name,vertices=vs,triangles=faces,face_colors=inks))

    surface('upper_relief','天然高地・人工台地',[foot,shoulder,top],
            ['#626c68','#737d73','#838a79'],[[0]*count,[780+220*math.cos(a) for a in angles],[1820]*count])
    # A green, stepped south-facing apron, visible as a narrow distant band.
    green = [[-3700,1650,1450],[2500,850,1450],[9400,1750,1450],
             [10100,7950,1890],[3000,7900,1890],[-3900,9000,1890]]
    green.extend([[-3900,10000,1890],[3000,10000,1890],[10100,10000,1890]])
    faces=[[0,1,4],[0,4,5],[1,2,3],[1,3,4],[5,4,7],[5,7,6],[4,3,8],[4,8,7]]
    meshes.append(dict(id='garden',name='人工緑化テラス',vertices=green,
                       triangles=faces,face_colors=['#809972']*len(faces)))
    # The crest has a landing and retaining sides; the film endpoint can use this
    # terrace at eye level as well as its long south-facing strip in the panorama.
    for i,(x,y,w,d,h,c) in enumerate([
        (3250,9030,175,980,69.9,'#a0a496'),(3460,9420,520,105,70,'#a0a496'),
        (3810,9480,145,90,96,'#acb1a3'),(4040,9530,180,100,110,'#9ba89d'),
        (2850,9680,90,200,90,'#a1aaa0'),(4100,9850,380,90,108,'#a0a9a3')]):
        boxes.append(dict(id=f'plaza_{i}',kind='upper_plaza',center=[x,y,1821],size=[w,d,h],color=c))
    for i,(a,b) in enumerate([(3,8),(8,7),(7,6),(6,5)]):
        x,y,z=green[a];x1,y1,z1=green[b]
        meshes.append(dict(id=f'garden_retaining_{i}',name='台地擁壁',
            vertices=[[x,y,1818],[x1,y1,1818],[x1,y1,z1],[x,y,z]],
            triangles=[[0,1,2],[0,2,3]],face_colors=['#7a8376']*2))
    # Industrial headland: flat crown matches all district XYZ points. The north
    # lip falls to the housing basin in 1.5 km. No wall closes the basin.
    base = [[-9000,-98900],[9000,-98900],[9800,-86500],[5800,-86450],
            [0,-86500],[-6400,-86420],[-9800,-86600]]
    crown = [[-6500,-97400],[6500,-97400],[6500,-88000],[5500,-88000],
             [0,-88000],[-5500,-88000],[-6500,-88000]]
    surface('district_terrace','工業区内縁高台',[base,crown],['#5e6967','#576460'],
            [[0]*len(base),[680]*len(crown)])
    outer_z=[130+round(80*math.cos(a*3)) for a in angles]
    for i,(name,start,end,h) in enumerate([('北側自然稜線',8,27,760),('西側堤防',33,43,460),
                                            ('東側管理高地',65,71,380),('南西隔離帯',46,51,290)]):
        ridge = outer[start:end+1]
        inner = [[round(.80*x),round(.82*y)] for x,y in ridge]
        inner.reverse()
        poly = ridge+inner
        zones.append(dict(id=f'rim{i}',name=name,polygon=poly,z=6,color='#536367'))
        vs=[]; fs=[]
        for j,(x,y) in enumerate(ridge):
            vs.extend([[x,y,outer_z[start+j]],[round(x*.90),round(y*.91),round(h*(.72+.25*math.sin(j)))],
                       [round(x*.8),round(y*.82),0]])
            if j:
                for k in [0,1]:
                    a=3*(j-1)+k
                    fs.extend([[a,a+3,a+4],[a,a+4,a+1]])
        meshes.append(dict(id=f'ridge{i}',name=name,vertices=vs,triangles=fs,face_colors=['#576263']*len(fs)))
    zones[:0]=[dict(id='lower',name='下層居住区',polygon=low,z=0,color='#43565c'),
               dict(id='high',name='中央高地区',polygon=foot,z=0,color='#798274')]
    for key,name,cx,cy,w,d,n,col in [
            ('affluent','富裕層居住区',-6200,15000,8000,5100,64,'#b2b6a7'),
            ('science','科学技術区',7000,21000,8200,4300,57,'#a7b6b5'),
            ('politics','政治中枢区',5500,13400,5700,4400,35,'#b8b7aa')]:
        poly=rect(cx-w/2,cy-d/2,w,d)
        zones.append(dict(id=key,name=name,polygon=poly,z=1825,color=col))
        for j in range(n):
            x,y=rng.randint(int(cx-w/2+200),int(cx+w/2-200)),rng.randint(int(cy-d/2+200),int(cy+d/2-200))
            boxes.append(dict(id=f'{key}_{j}',kind=key,center=[x,y,1826],size=[rng.randint(80,270),rng.randint(70,190),rng.randint(40,165)],color=col))

    def line(key,name,kind,points,color):
        lines.append(dict(id=key,name=name,kind=kind,points=points,color=color))
    for i,ratio in enumerate([.61,.85]):
        path=[[round(p[0]*ratio),round(p[1]*ratio),3] for p in low]
        line(f'ring{i}','環状幹線','road',path+[path[0]],'#a79e88')
    for i in [2,9,18,26,33,41,49,54,61,68]:
        a,b=foot[i],low[i]
        mid=[round(a[0]*.4+b[0]*.6+3800),round(a[1]*.4+b[1]*.6)]
        line(f'radial{i}','放射幹線','road',[[*a,3],[*mid,3],[*b,3]],'#a79e88')
    for i,(name,x,y) in enumerate([('公共交通層',-58000,-27500),('水循環・境界結節',-6700,-24600),('地域保守層',39900,-32600),('資源回収系統',64000,29000),('排水処理系統',-71000,43600)]):
        markers.append(dict(id=f'met{i}',name=name,kind='metabolic',at=[x,y,-45-i*9]))
    for j,k in [(0,1),(1,2),(2,3),(4,0)]:
        a,b=markers[j]['at'],markers[k]['at']
        line(f'util{j}_{k}','地下代謝幹線','utility',[a,[b[0],a[1],b[2]],b],'#77a6af')
    for i,(key,name,pt) in enumerate([
        ('lower_street','高密度下層街区',[gate_x+640,-84900,1.65]),
        ('subsurface','地下・境界結節',[-6700,-24600,-54]),
        ('upper_edge','上層台地建築',[-6800,13400,1821.65]),
        ('inner_green','中央高地深部・人工緑化テラス',[3334,8970,1892.55])]):
        markers.append(dict(id=key,kind='pv',name=name,at=pt,sequence=i+1))
    path=[[gate_x,-87998,681.65]]+[m['at'] for m in markers if m['kind']=='pv']
    line('pv_axis','PV 取景轴','pv',path,'#e7b879')

    # Explicit metropolitan blocks contain repeatable, physically sized residential
    # towers. Store once as linked instances for Blender collection instancing.
    modules=[]
    for j in range(3):
        members=[]
        for row in range(4):
            for col in range(4):
                members.append(dict(center=[col*94+48+rng.randint(-8,8),row*86+43+rng.randint(-7,7),0],
                                    size=[rng.randint(30,67),rng.randint(25,58),rng.randint(64,153)],
                                    color=rng.choice(['#596264','#515b60','#656b6b','#46545a'])))
        modules.append(dict(id=f'housing{j}',period_m=[420,390],buildings=members))
    fields=[]
    def field(x,y,nx,ny,mod):
        fields.append(dict(id=f'block_{len(fields)}',origin_m=[round(x),round(y),0],repeat=[nx,ny],module=f'housing{mod}',
                           color=rng.choice(['#495c61','#536369','#4b5a60','#59686a','#526269'])))
    for y in range(-88200,104000,4400):
        for x in range(-122000,128000,5500):
            if not inside(x+2100,y+1700,low) or inside(x+2100,y+1700,foot):
                continue
            if x<gate_x+14200 and x+5500>gate_x-12500 and y<-77500 and y+4400>-98500:
                continue
            if inside(x+2100,y+1700,base): continue
            field(x+rng.randint(0,350),y+rng.randint(0,400),rng.randint(8,12),rng.randint(7,10),rng.randrange(3))
    # Near gate: staggered blocks from the base of the escarpment. Foreground,
    # skyline & distant terrace always share this same geometry.
    for row in range(7):
        for col in range(-7,8):
            field(gate_x+col*1750+(row%2)*250,-86360+row*1240,4,3,(row+col)%3)
    # Extra physical terraces on the escarpment give a layered near-field skyline.
    for row in range(4):
        y=-87680+row*310
        z=round(680*max(0,min(1,(-86500-y)/1500)))
        for col in range(-44,45):
            x=gate_x+col*111+(row%2)*48
            h=rng.randint(64,106)
            if row==0: h=rng.randint(58,80)
            boxes.append(dict(id=f'fore_{row}_{col}',kind='lower_tower',center=[x,y,z-15],
                              size=[rng.randint(40,76),rng.randint(36,68),h],color=rng.choice(['#515d61','#445258','#596468'])))
    # Actual contours are sections through the indexed relief, including the headland.
    for m in [q for q in meshes if q["id"] in ("upper_relief","district_terrace","ridge0","ridge1")]:
        for elevation in [240,540,960,1420]:
            for j,tri in enumerate(m["triangles"]):
                pts=[m["vertices"][k] for k in tri]
                hits=[]
                for a,b in zip(pts,pts[1:]+pts[:1]):
                    if min(a[2],b[2])<elevation<=max(a[2],b[2]):
                        u=(elevation-a[2])/(b[2]-a[2])
                        hits.append([round(a[0]+u*(b[0]-a[0]),2),round(a[1]+u*(b[1]-a[1]),2),elevation])
                if len(hits)==2:line(f'iso_{m["id"]}_{elevation}_{j}',f'{elevation} m','contour',hits,'#869388')
    for m,aim in zip([a for a in markers if a["kind"]=="pv"],
                     [[gate_x+840,-84200,4],[-6100,-23900,-54],[-4700,15300,1840],[3460,9090,1890]]):
        m["look_at_m"]=aim
    for j,(ix,iy,typ) in enumerate([(-112000,47000,'物流'),(76500,81000,'生産'),(117000,-22000,'監視・隔離')]):
        for k in range(9):
            bx=ix+(k%3-1)*780;by=iy+(k//3-1)*620
            boxes.append(dict(id=f'outer_{j}_{k}',kind='outer_infrastructure',name=typ,center=[bx,by,0],size=[460,160,45],color='#7c8379'))
    return dict(id='city',parent=None,origin_m=[0,0,0],boundary=outer,zones=zones,lines=lines,
                markers=markers,buildings=boxes,terrain=meshes,building_modules=modules,instance_fields=fields)

"""Compose the unmodified WebGL frames and draw sections from the ray audit."""
from pathlib import Path
import json,math,sys
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
src=Path(sys.argv[1])
out=Path(__file__).resolve().parents[1]/'evidence'
names={'R0':'R0    现状参照','R0p':'R0′    直线基准','R1':'R1    宽湾','R2':'R2    局部凹口'}
data={i:json.loads((src/(i+'.json')).read_text('utf8')) for i in names}
bg='#102227';fg='#ecf0e9';mute='#aac1be';gold='#efbe7d';green='#abd38b'
@lru_cache(None)
def font(n):
    return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
def canvas(w,h,title,note):
    global img,d
    img=Image.new('RGB',(w,h),bg);d=ImageDraw.Draw(img)
    label(26,14,'PV   /   03      '+title,29)
    label(26,57,note,19,mute)
def label(x,y,s,n=20,col=fg,anchor='lt'):
    d.text((x,y),s,font=font(n),fill=col,anchor=anchor)
def save(name):
    img.save(out/('terrain_'+name+'.png'))
def section(local,ex):
    length=1000 if local else 100000
    width=1000 if local else 2800
    low,high=(-100,800) if local else (-250,2250)
    sx=width/length;sz=sx*ex
    height=round((high-low)*sz)
    cols=2 if local else 1
    pitch=height+127
    canvas((width+135)*cols,110+pitch*(4//cols),('门外 0 – 1 km' if local else '大门至高地  0 – 100 km')+('    等比例 1:1' if ex==1 else f'    垂直 ×{ex}'),
      '横轴从门外沿终点方位量起  ·  标高 m  /  青灰为地形，浅灰为住宅，绿色为绿化坡面，金线为屋顶极限视线（含曲率修正）')
    for j,(i,r) in enumerate(data.items()):
        m=r['metrics'];D=m['D'];x0=82+j%cols*(width+135);y0=160+j//cols*pitch
        X=lambda t:x0+round(t*sx)
        Y=lambda z:y0+round((high-z)*sz)
        drop=.87*(length-2)**2/12742000
        note=f"{names[i]}      D {D} m       屋顶地平线 {m['roof_horizon_deg']:.3f}°  @ {m['roof_range_m']/1000:.1f} km       末端曲率下降 {drop:.2f} m"
        label(x0,y0-44,note,20,gold if i!='R0' else mute)
        d.rectangle((x0,y0,x0+width,y0+height),'#1a3239')
        for a in range(11):
            x=X(a*length/10)
            d.line((x,y0,x,y0+height),'#324a50')
            label(x,y0+height+12,str(a*100 if local else a*10)+((' m' if local else ' km') if a==10 else ''),16,mute,'mt')
        for z in range(0,high+1,100 if local else 1000 if ex==1 else 500):
            y=Y(z)
            d.line((x0,y,x0+width,y),'#577377' if not z else '#324a50')
            label(x0-10,y,str(z),16,mute,'rm')
        # Use the upper envelope of every intersected terrain face. Keep narrow
        # vertical risers through the original section vertices at local scale.
        heights=[low]*(width+1);inks=[mute]*(width+1)
        for tag,(a,h),(b,k) in r['cuts']:
            a+=2;b+=2
            if tag=='rim' and a>31:continue
            if a>length or b<0:continue
            for n in range(max(0,round(a*sx)),min(width,round(b*sx))+1):
                z=h+(k-h)*max(0,min(1,(n/sx-a)/(b-a))) if b>a else max(h,k)
                if z>=heights[n]:
                    heights[n]=z;inks[n]=green if tag=='garden' else '#81b7b7'
        if 'section' in r:
            for (a,h),(b,k) in zip(r['section'],r['section'][1:]):
                for n in range(round(a*sx),round(b*sx)+1):
                    heights[n]=h+(k-h)*max(0,min(1,(n/sx-a)/(b-a))) if b>a else k
        for n,z in enumerate(heights):
            x=x0+n
            d.line((x,Y(z),x,Y(low)),'#35585c')
            if n:d.line((x-1,Y(heights[n-1]),x,Y(z)),inks[n],3 if inks[n]==green else 2)
        for a,b,h,k in r['roofs']:
            if a+2<length:
                d.rectangle((X(a+2),Y(h),min(X(b+2),X(length)),Y(k)),'#c0ccca')
        pts=[]
        for n in range(width+1):
            t=max(0,n/sx-2)
            z=D+5.8+t*math.tan(math.radians(m['roof_horizon_deg']))+.87*t*t/12742000
            pts.append((x0+n,Y(z)))
        d.line(pts,gold,2)
        if local and i!='R0':
            for k,txt in [(32.5,'挡墙 55 m'),(r['section'][-2][0],'坡脚'),(r['section'][-1][0],'缓冲带结束')]:
                x=X(k);d.line((x,Y(510),x,Y(375)),mute);label(x,Y(540),txt,17)
    save(('local' if local else 'city')+('_true' if ex==1 else '_x'+str(ex)))
for local,scale in [(False,1),(False,6),(True,1),(True,2)]:section(local,scale)
for key,title in [('near','近景'),('side','走出侧视'),('end','拉远终点   /   35°'),('long','长焦终点   /   15°'),('plan','南缘平面')]:
    plan=key=='plan'
    w,h=(560,308) if plan else (1920,1080)
    canvas(w*2+72,h*2+238,title,'虚线为原南缘  ·  浅色点为大门  ·  北向上' if plan else '1920 × 1080   /   能见度 200 km   /   曲率开启   /   垂直 ×1   /   四格相对眼位、朝向与焦距一致')
    for j,i in enumerate(names):
        x=24+j%2*(w+24);y=139+j//2*(h+67);m=data[i]['metrics']
        label(x,y-36,f"{names[i]}     D {m['D']} m   /   顶面 {m['crest']} m    ·    {m['lower_km2']:,.1f} km²",18 if plan else 24,gold)
        frame=Image.open(src/f'{i}_{key}.png')
        assert frame.size==(w,h)
        img.paste(frame,(x,y))
    save(key)
canvas(1984,1000,'气象能见度   /   35° 终点','中央 640 × 158 px 原尺寸裁切  ·  不调色  ·  数值为全实例光线投射 ΔE00，截图沿用互动页远景抽样')
for j,i in enumerate(names):
    for k,km in enumerate([60,120,200]):
        x=16+656*k;y=145+219*j
        v=data[i]['metrics']['views']['35']['visibility_km'][str(km)]
        label(x,y-32,f"{names[i]}      {km} km       ΔE00   {v['deltaE00']:.3f}",19,gold)
        img.paste(Image.open(src/f'{i}_fog{km}.png').crop((640,370,1280,528)),(x,y))
save('visibility')
canvas(1968,1070,'两翼入画   /   35° 终点','1920 × 182 px 原尺寸裁切  ·  能见度 200 km  ·  护坡高度取左、右各自单列可见像素最大值')
for j,i in enumerate(names):
    v=data[i]['metrics']['views']['35'];y=138+234*j
    label(24,y-33,f"{names[i]}       左 {v['left']['height_px']} px    /    右 {v['right']['height_px']} px",21,gold)
    img.paste(Image.open(src/f'{i}_end.png').crop((0,353,1920,535)),(24,y))
save('wings')

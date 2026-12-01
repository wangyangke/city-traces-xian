"""Build the interpretive Yongning Gate and Great Wild Goose Pagoda scenes in meters."""

import argparse
from collections import defaultdict
from io import BytesIO
import math
from pathlib import Path
import random

from PIL import Image, ImageDraw, ImageFilter

from build_pit import Gltf, Environment, cross, normal, subtract


def jpeg(image):
    result = BytesIO()
    image.save(result, format="JPEG", quality=91, optimize=True)
    return result.getvalue()


def brickwork(seed, tones, courses=10):
    rng = random.Random(seed)
    width, height = (1024, 512)
    surface = Image.new("RGB", (width, height), (50, 47, 43))
    draw = ImageDraw.Draw(surface)
    step_x, step_y = width / 8, height / courses
    for row in range(courses):
        for col in range(-1, 8):
            x = int((col + .5 * (row % 2)) * step_x)
            y = round(row * step_y)
            right, bottom = x + int(step_x) - 3, round((row + 1) * step_y) - 3
            tone = rng.choice(tones)
            draw.rectangle((x + 1, y + 1, right, bottom), fill=tone)
            draw.line((x + 2, y + 2, right - 2, y + 2), fill=tuple(v + 22 for v in tone), width=2)
            draw.line((x + 2, bottom, right, bottom), fill=tuple(max(0, v - 17) for v in tone), width=2)
            for _ in range(110):
                px, py = rng.randint(x + 2, right - 3), rng.randint(y + 3, bottom - 1)
                shift = rng.randint(-26, 15)
                draw.line((px, py, px + rng.randint(0, 6), py),
                          fill=tuple(max(0, min(255, value + shift)) for value in tone))
            if rng.random() < .56:
                dx, dy = rng.randint(x + 7, right - 14), rng.randint(y + 6, bottom - 5)
                draw.line([(dx, dy), (dx + 6, dy - 1), (dx + 13, dy + 2)],
                          fill=tuple(max(0, value - 28) for value in tone))
    return jpeg(surface.filter(ImageFilter.GaussianBlur(.35)))


class Architecture(Environment):
    def __init__(self, asset):
        super().__init__(asset)
        self.mapping = defaultdict(lambda: (4, 4))

    def face(self, tone, vertices, mapping="floor"):
        positions, normals, uvs = self.batch[tone]
        sx, sy = self.mapping[tone]
        for i in range(1, len(vertices) - 1):
            triangle = (vertices[0], vertices[i], vertices[i + 1])
            face_normal = normal(cross(subtract(triangle[1], triangle[0]), subtract(triangle[2], triangle[0])))
            for x, y, z in triangle:
                positions.append((x, y, z))
                normals.append(face_normal)
                nx, ny, nz = map(abs, face_normal)
                if ny > max(nx, nz):
                    uvs.append((x / sx, z / sy))
                else:
                    uvs.append(((x if nz > nx else z) / sx, -y / sy))

    def bake(self):
        for material, streams in self.batch.items():
            unique, indices = {}, []
            for vertex in zip(*streams):
                indices.append(unique.setdefault(vertex, len(unique)))
            positions, normals, uvs = zip(*unique)
            name = self.gltf.data["materials"][material]["name"]
            self.gltf.place(name, self.gltf.mesh(name, positions, normals, uvs, indices, material))

    def tapered_block(self, tone, x, y, z, lower, upper, height):
        def corners(width, length, h):
            return [(x-width/2,h,z-length/2), (x-width/2,h,z+length/2),
                    (x+width/2,h,z+length/2), (x+width/2,h,z-length/2)]
        floor, top = corners(*lower, y), corners(*upper, y+height)
        self.face(tone, top)
        for i in range(4):
            j = (i+1) % 4
            self.face(tone, [floor[i],floor[j],top[j],top[i]])

    def skyline(self, warm=False):
        shades = ((178,203,219),(222,218,186),(228,193,143)) if warm else (
            (156,182,212),(215,224,221),(220,211,185))
        img = Image.new("RGB", (512, 256))
        colors = []
        for row in range(256):
            t = row/255
            lo, hi, blend = (*shades[:2], t/.51) if t<.51 else (*shades[1:], (t-.51)/.49)
            for x in range(512):
                long = math.sin(x*math.pi/256)
                cloud_center = .34 + .053*math.sin(x*.035)+.025*math.sin(x*.152)
                haze = max(0, .44-abs(t-.48)*1.8)
                cloud = haze*max(0, 1-abs(t-cloud_center)*38)*(.55+.45*long)
                colors.append(tuple(round((a+(b-a)*blend)*(1-cloud)+255*cloud) for a,b in zip(lo,hi)))
        img.putdata(colors)
        texture = self.gltf.texture(jpeg(img))
        sky = self.gltf.material("Open sky", "101215", both=True)
        self.gltf.data["materials"][sky].update(emissiveTexture={"index":texture}, emissiveFactor=[.93,.93,.93])
        vertices, normals, uv, triangles = [], [], [], []
        lat, lon, radius = 20, 48, 234.0
        for i in range(lat+1):
            angle = math.pi * i/lat
            for j in range(lon+1):
                yaw = math.tau*j/lon
                vector = (math.sin(angle)*math.cos(yaw), math.cos(angle), math.sin(angle)*math.sin(yaw))
                vertices.append(tuple(axis*radius for axis in vector))
                normals.append(tuple(-axis for axis in vector))
                uv.append((j/lon,i/lat))
        for i in range(lat):
            for j in range(lon):
                a = i*(lon+1)+j
                b = a+lon+1
                triangles.extend((a,b,a+1, a+1,b,b+1))
        self.gltf.place("Open sky", self.gltf.mesh("Open sky", vertices,normals,uv,triangles,sky))


def palette(g):
    def plain(name, hexvalue, roughness=.86):
        return g.gltf.material(name, hexvalue, roughness=roughness, both=True)
    def tiled(name, colors, size, seed, courses=10):
        texture = g.gltf.texture(brickwork(seed, colors, courses))
        material = g.gltf.material(name, "FFFFFF", roughness=.95,texture=texture,both=True)
        g.mapping[material] = size
        return material
    return {
        "wall": tiled("Worn grey city bricks", [(112,111,103),(109,109,103),(121,117,107),(104,108,104),(117,114,106)], (3.15,2.5),71),
        "tower": tiled("Ochre brickwork", [(140,131,112),(141,133,118),(134,125,110),(147,135,113),(128,124,112)], (2.9,2.2),92),
        "paving": tiled("Stone paving", [(108,109,102),(122,121,109),(130,126,112),(115,114,111),(141,134,121)], (7.2,4.4),31,6),
        "court": tiled("Courtyard granite", [(130,124,111),(142,136,122),(153,144,129),(148,144,138),(126,121,113)], (10.4,7.3),209,6),
        "lightstone": plain("Dressed stone edges","A29885"),
        "shadowstone": plain("Shadow beneath stone lintels","7B7465"),
        "archring": [plain(f"Cut stone {i}", shade) for i,shade in enumerate(("A19A89","7E776A","90897A","9E9382"))],
        "wood": plain("Cinnabar timber","6C382B"), "woodlight": plain("Painted red beam ends","955039"),
        "teal": plain("Faded blue-green painted brackets","48625F"), "gold": plain("Weathered ochre trim","A98A54"),
        "roof": plain("Slate roof tiles","3F4A4E"), "roll": plain("Raised tile rolls","5C6563"),
        "ridge": plain("Dark roof ridge","323F42"), "shadow": plain("Lattice and recessed spaces","302A25"),
        "sill": plain("Cold stone at paving joints","6A6C61"),
        "grass": plain("Moss and dry grass","6C7458"), "water": plain("Moat water","607C80", .31),
        "ripple": plain("Water reflections","7F9698", .45), "bark": plain("Cypress timber","67503A"),
        "leaves": [plain(f"Grove leaves {i}", shade) for i,shade in enumerate(("394E3D","566945","747A4C","3F5B48","919259"))],
    }


def masonry_opening(g, m, width, height, depth, z, floor, radius, spring, rings=True):
    """Place a genuine through-opening and individual voussoirs on both faces."""
    y0 = floor + spring
    cut = width/2 - radius
    for sign in (-1, 1):
        g.box(m["wall"], sign*(radius+cut/2), floor+height/2, z, cut, height, depth)
    crown = floor + spring + radius + .075
    g.box(m["wall"],0,(crown+floor+height)/2,z,2*radius,floor+height-crown,depth)
    front, back = z+depth/2, z-depth/2
    steps = 20
    for i in range(steps):
        a, b = math.pi*(1-i/steps), math.pi*(1-(i+1)/steps)
        p, q = (radius*math.cos(a),y0+radius*math.sin(a)), (radius*math.cos(b),y0+radius*math.sin(b))
        for face_z, sign in ((front,1),(back,-1)):
            panel = [(p[0],p[1],face_z),(q[0],q[1],face_z),(q[0],crown,face_z),(p[0],crown,face_z)]
            g.face(m["wall"], panel[::sign])
            if rings:
                ring_z=face_z+sign*.048
                ring = []
                for angle, dist in ((a,radius),(b,radius),(b,radius+.54),(a,radius+.54)):
                    inset = -.008 if angle==a else .008
                    ring.append((math.cos(angle+inset)*dist,y0+math.sin(angle+inset)*dist,ring_z))
                g.face(m["archring"][i%len(m["archring"])], ring[::sign])
        g.face(m["wall"], [(q[0],q[1],front),(p[0],p[1],front),(p[0],p[1],back),(q[0],q[1],back)])
    for edge in (-radius,radius):
        if rings:
            for zz in (front,back):
                g.box(m["lightstone"],edge*1.087,floor+spring/2,zz,.46,spring,.12)
        g.face(m["wall"],[(edge,floor,back),(edge,y0,back),(edge,y0,front),(edge,floor,front)])


def roof(g, m, x, y, z, width, depth, rise):
    """Hip roof profile with turned eave corners, tiles, and ridge saddles."""
    steps = 9
    def profile(t, u, side, crossing=False):
        w = width*.5*(1-.29*t)
        d = depth*.5*(1-.974*t)
        edge = rise*.23*(abs(u)**6)*(1-t)**2
        hump = y+rise*(.36*t+.64*t*t)+edge
        if crossing:
            return (x+w*side,hump,z+d*u)
        return (x+w*u,hump,z+d*side)
    for side in (-1,1):
        for crossing in (False,True):
            divisions = 16 if not crossing else 8
            for i in range(steps):
                for j in range(divisions):
                    a,b,u,v = i/steps,(i+1)/steps,2*j/divisions-1,2*(j+1)/divisions-1
                    faces = [profile(a,u,side,crossing),profile(a,v,side,crossing),
                             profile(b,v,side,crossing),profile(b,u,side,crossing)]
                    g.face(m["roof"],faces)
            count = int((depth if crossing else width)/.38)
            for j in range(count+1):
                u = 2*j/count-1
                half = .0025 if width>16 else .004
                for i in range(steps):
                    a,b = i/steps,(i+1)/steps
                    curve = [profile(a,u-half,side,crossing),profile(a,u+half,side,crossing),
                             profile(b,u+half,side,crossing),profile(b,u-half,side,crossing)]
                    g.face(m["roll"],[(px,py+.012,pz) for px,py,pz in curve])
    g.box(m["ridge"],x,y+rise,z,width*.748,.36,.41)
    g.box(m["roll"],x,y+rise+.16,z,width*.69,.16,.18)
    for sign in (-1,1):
        for step in range(4):
            g.box(m["ridge"],x+sign*(width*.355+step*.135),y+rise+.12+step*.13,z,.45,.32,.42)


def timber_hall(g, m, x, y, z, width, depth, tall=True):
    height = 4.25 if tall else 2.85
    g.box(m["lightstone"],x,y+.18,z,width+.6,.36,depth+.55)
    g.box(m["shadow"],x,y+height*.52,z,width-.50,height,depth-.40)
    for side in (-1,1):
        zz=z+side*depth/2
        for i in range(7):
            px=x+width*(-.475+i*.95/6)
            g.box(m["woodlight"],px,y+height*.51,zz,.23,height*.98,.30)
            g.box(m["lightstone"],px,y+.40,zz,.38,.18,.41)
            g.box(m["teal"],px,y+height*.85,zz,.48,.21,.66)
            g.box(m["gold"],px,y+height*.92,zz,.61,.11,.81)
        g.box(m["wood"],x,y+height,zz,width+.16,.26,.34)
        g.box(m["teal"],x,y+height+.22,zz,width+.45,.15,.40)
        for i in range(6):
            px=x+width*(-.395+i*.158)
            g.box(m["wood"],px,y+height*.47,zz-side*.094,width*.139,height*.50,.072)
            for j in range(7):
                g.box(m["shadow"],px+width*.015*(j-3),y+height*.57,zz+side*.026,.080,height*.22,.058)
            for offset in (.47,.53,.63):
                g.box(m["shadow"],px,y+height*offset,zz+side*.032,width*.132,.068,.055)
        px=x+side*width/2
        g.box(m["wood"],px,y+height*.47,z,.21,height*.70,depth*.91)
        g.box(m["teal"],px,y+height*.94,z,.40,.22,depth+.23)
        for j in range(5):
            zz=z+depth*(j-2)*.203
            g.box(m["woodlight"],px+side*.13,y+height*.52,zz,.24,height*.93,.25)
            g.box(m["gold"],px+side*.15,y+height*.87,zz,.58,.15,.47)
            if j<4:
                g.box(m["shadow"],px+side*.118,y+height*.57,zz+depth*.101,.075,height*.34,depth*.152)
                for k in range(5):
                    g.box(m["woodlight"],px+side*.173,y+height*.57,zz+depth*(.052+k*.024),.047,height*.34,.072)
    if tall:
        g.box(m["wood"],x,y+height+1.54,z,width*.78,3.5,depth*.77)
        roof(g,m,x,y+height+.33,z,width+1.42,depth+1.3,1.78)
        g.box(m["teal"],x,y+height+2.84,z,width*.83,.22,depth*.83)
        roof(g,m,x,y+height+3.0,z,width*.87,depth*.94,2.28)
    else:
        roof(g,m,x,y+height+.19,z,width+1.16,depth+1.26,1.43)


def parapet(g,m,x1,x2,y,z,teeth):
    g.box(m["wall"],(x1+x2)/2,y+.40,z,x2-x1,.80,.75)
    g.box(m["lightstone"],(x1+x2)/2,y+.82,z,x2-x1,.10,.83)
    if teeth:
        count=math.ceil((x2-x1)/2.48)
        for i in range(count):
            x=x1+(x2-x1)*(i+.5)/count
            g.box(m["wall"],x,y+1.11,z,1.27,.61,.74)
            g.box(m["lightstone"],x,y+1.45,z,1.36,.09,.80)


def cypress(g,m,x,z,height,seed):
    rng = random.Random(seed)
    g.box(m["bark"],x,height*.30,z,height*.059,height*.61,height*.055)
    for i in range(7):
        angle = i * 2.39996
        fraction = i / 6
        offset = height * rng.uniform(.085,.208) * (1-fraction*.75)
        xx, zz = x+offset*math.cos(angle), z+offset*math.sin(angle)
        yy = height * (.38+.54*fraction)
        radius = height * rng.uniform(.104,.154) * (1-fraction*.50)
        rings = []
        for sy, scale in ((-.83,.51),(-.34,1.0),(.35,.86),(.85,.42)):
            rings.append([(xx+math.cos(angle+math.tau*j/7)*radius*scale*rng.uniform(.85,1.12),
                           yy+(sy+rng.uniform(-.099,.099))*radius*1.56,
                           zz+math.sin(angle+math.tau*j/7)*radius*scale*rng.uniform(.85,1.12)) for j in range(7)])
        tone = m["leaves"][rng.randrange(4)]
        g.face(tone,rings[0])
        g.face(tone,rings[-1][::-1])
        for lower,upper in zip(rings,rings[1:]):
            for j in range(7):
                k=(j+1)%7
                g.face(tone,[lower[j],lower[k],upper[k],upper[j]])


def city_gate(g,m):
    g.skyline(warm=True)
    g.box(m["grass"],0,-.55,4,275,.90,259)
    g.box(m["paving"],0,-.022,5,142,.12,72)
    g.box(m["water"],0,.035,49,260,.018,11.4)
    for sign in (-1,1):
        g.box(m["lightstone"],0,.17,49+sign*5.8,240,.23,.31)
    rng=random.Random(74)
    for k in range(145):
        x=rng.uniform(-115,115)
        if abs(x)>5.2:
            g.box(m["ripple"],x,.047,rng.uniform(43.6,54.1),rng.uniform(.4,3.9),.006,.017)
    g.box(m["paving"],0,.26,49,8.35,.46,14.95)
    for sign in (-1,1):
        g.box(m["lightstone"],sign*4.02,.82,49,.34,.69,15.2)
        for j in range(9):
            g.box(m["lightstone"],sign*4.01,.89,42.1+j*1.72,.38,.89,.31)
    wall_y=11.40
    for sign in (-1,1):
        g.tapered_block(m["wall"],sign*58.0,0,-8.2,(88.8,17),(88.8,14.2),wall_y)
        g.box(m["paving"],sign*58.0,wall_y+.025,-8.2,88.8,.068,14.18)
        a,b=sorted((sign*13.6,sign*102.3))
        parapet(g,m,a,b,wall_y,-1.36,True)
        parapet(g,m,a,b,wall_y,-15.02,False)
        g.tapered_block(m["wall"],sign*22.8,0,15.0,(5.85,32.5),(5.12,32),8.15)
        g.box(m["lightstone"],sign*22.8,8.20,15.0,5.3,.14,32.0)
        for j in range(12):
            g.box(m["wall"],sign*24.9,8.55,1.9+j*2.34,.65,.65,1.19)
    masonry_opening(g,m,28,wall_y,15.0,-8.2,0,3.07,3.55)
    g.box(m["lightstone"],0,wall_y-.18,-8.2,28.4,.27,15.2)
    timber_hall(g,m,0,wall_y+.08,-8.0,24.6,10.85)
    masonry_opening(g,m,47.0,8.25,5.3,28.0,0,2.68,2.82)
    g.box(m["lightstone"],0,8.25,28,47.12,.27,5.36)
    timber_hall(g,m,0,8.40,28,16.2,5.1,tall=False)
    parapet(g,m,9.3,23.4,8.48,30.52,True)
    parapet(g,m,-23.4,-9.3,8.48,30.52,True)
    for arm in (-1,1):
        for j in range(17):
            x=arm*(29+j*4.86)
            cypress(g,m,x,36+math.sin(j*.83)*2.6,rng.uniform(2.7,5.6),j+18*arm)
            if j%2==0:
                cypress(g,m,x,-22+math.sin(j*.4)*3,rng.uniform(4.6,8),j+91)
        for j in range(5):
            x=arm*(18+j*13.8)
            timber_hall(g,m,x,.08,-28-rng.uniform(0,4),rng.uniform(8.2,12),5.4,tall=False)
    for x in (-7.6,7.6):
        g.box(m["lightstone"],x,.28,34.3,1.1,.55,2.37)
        g.box(m["shadowstone"],x,.55,34.3,.91,.32,2.14)


def pagoda(g,m):
    g.skyline()
    g.box(m["grass"],0,-.42,14,251,.8,237)
    for side in (-1,1):
        g.box(m["court"],side*22,.043,13,15.3,.10,69.6)
        g.box(m["lightstone"],side*12.4,.09,26,.23,.12,74)
    g.box(m["court"],0,.056,32,25,.13,129)
    g.box(m["paving"],0,.125,22,10.2,.043,68)
    g.box(m["lightstone"],0,.44,0,30.9,.83,29.6)
    g.box(m["shadowstone"],0,.95,0,29.6,.46,28.6)
    g.box(m["lightstone"],0,1.27,0,28.5,.27,27.3)
    for step in range(8):
        g.box(m["archring"][step%4],0, .14 +step*.074, 17.64-step*.37, 7.8, .25+step*.148, .46)
    for side in (-1,1):
        g.box(m["lightstone"],side*4.25,.43,16.80,.32,.65,2.85)
    y=1.42
    widths=(24.5,22.5,20.8,18.7,16.3,14.1,12.0)
    story_heights=(9.9,9.2,8.6,8.2,7.7,7.2,6.1)
    for level,(width,height) in enumerate(zip(widths,story_heights)):
        eave=y+height
        core = width - (.20 if level else 2.32)
        g.box(m["tower"],0,y+height/2,0,core,height,core)
        divisions = 8 if level<2 else 6 if level<4 else 4
        opening = 1.21 if level else 2.08
        opening_y = y+(1.73 if level else .85)
        spring = .93 if level else 2.56
        face = width*.50
        for side in (-1,1):
            for crossing in (False,True):
                def xyz(a,b,c):
                    return (c*side,b,a) if crossing else (a,b,c*side)
                def component(tone,u,base,along,w,h,d):
                    xyz0=xyz(u,base,along)
                    g.box(tone,*xyz0,*((d,h,w) if crossing else (w,h,d)))
                for col in range(divisions+1):
                    u = width*(col/divisions-.5)*.914
                    if col!=divisions//2:
                        component(m["tower"],u,y+height*.46,face+.18,.48,height*.82,.43)
                        component(m["lightstone"],u,y+height*.87,face+.23,.79,.32,.56)
                component(m["tower"],0,eave-.88,face+.21,width+.62,.34,.52)
                component(m["shadowstone"],0,opening_y-.14,face+.17,opening*2.52,.26,.65)
                cut=face+.23
                recess=cut if level else cut-1.13
                top=opening_y+spring+opening+.025
                if level==0:
                    for edge in (-1,1):
                        component(m["tower"],edge*(opening+face)/2,y+height/2,face-.455,
                                  face-opening,height,1.11)
                    component(m["tower"],0,(top+eave)/2,face-.455,2*opening,eave-top,1.11)
                    component(m["tower"],0,(y+opening_y)/2,face-.455,2*opening,opening_y-y,1.11)
                body=[(-opening,opening_y),(opening,opening_y)]
                body.extend((opening*math.cos(i*math.pi/18),opening_y+spring+opening*math.sin(i*math.pi/18)) for i in range(19))
                g.face(m["shadow"],[xyz(a,b,recess) for a,b in body])
                for i in range(18):
                    a,b=i*math.pi/18,(i+1)*math.pi/18
                    wedge=[xyz(math.cos(t)*r,opening_y+spring+math.sin(t)*r,cut+.031)
                           for t,r in ((a,opening),(b,opening),(b,opening+.28),(a,opening+.28))]
                    g.face(m["archring"][i%4],wedge)
                    if level==0:
                        p,q = ((math.cos(t)*opening,opening_y+spring+math.sin(t)*opening) for t in (a,b))
                        face_z=face+.10
                        g.face(m["tower"],[xyz(*point) for point in ((p[0],p[1],face_z),(q[0],q[1],face_z),
                                                                     (q[0],top,face_z),(p[0],top,face_z))])
                        g.face(m["tower"],[xyz(*point) for point in ((p[0],p[1],cut+.031),(q[0],q[1],cut+.031),
                                                                     (q[0],q[1],recess),(p[0],p[1],recess))])
                for edge in (-opening-.16,opening+.16):
                    component(m["archring"][2],edge,opening_y+spring/2,cut+.017,.30,spring,.19)
                if level==0:
                    for position in (-3.98,3.98):
                        component(m["shadowstone"],position,opening_y+1.09,cut-.067,.95,1.86,.17)
                        component(m["archring"][1],position,opening_y+1.10,cut+.041,.64,1.62,.12)
        for offset,span,thickness in ((-.66,.55,.28),(-.39,.91,.22),(-.11,1.24,.29),(.13,1.42,.22)):
            g.box(m["tower"],0,eave+offset,0,width+span,thickness,width+span)
        g.box(m["shadowstone"],0,eave+.26,0,width+1.02,.076,width+1.02)
        y=eave+.26
    g.tapered_block(m["ridge"],0,y,0,(13.25,13.25),(2.45,2.45),2.03)
    for i,shape in enumerate((2.75,2.48,1.84,1.22)):
        g.box(m["lightstone"],0,y+2.26+i*.36,0,shape,.32,shape)
    g.tapered_block(m["shadowstone"],0,y+3.38,0,(1.26,1.26),(.28,.28),.94)
    rng=random.Random(649)
    for side in (-1,1):
        for i in range(5):
            z=14.2+i*10.9
            g.box(m["tower"],side*28,.84,z,1.26,1.72,10.95)
            g.box(m["roll"],side*28,1.75,z,1.54,.29,10.98)
            cypress(g,m,side*(18.3+rng.uniform(-1.6,1.6)),z,rng.uniform(4.7,8.5), 65+i*side)
            if i%2==0:
                cypress(g,m,side*34.2,z-2.7,rng.uniform(6.8,10.2),12+i*side)
        timber_hall(g,m,side*16.5,.18,-20.4,12.7,6.1,tall=False)
        for z in (23.4,53.5,70):
            g.box(m["shadowstone"],side*9.7,.21,z,1.4,.39,1.42)
            g.tapered_block(m["lightstone"],side*9.7,.41,z,(.98,.98),(.70,.70),.79)
            g.box(m["lightstone"],side*9.7,1.25,z,1.05,.25,1.05)
    g.box(m["tower"],0,1.42,-34,59.0,2.85,1.05)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    options = parser.parse_args()
    options.output.mkdir(parents=True, exist_ok=True)
    for name, make in (("yongning", city_gate),("wild-goose",pagoda)):
        model = Gltf()
        model.data["asset"]["generator"] = "City Traces · Xi'an illustrative landmarks"
        geometry = Architecture(model)
        make(geometry, palette(geometry))
        geometry.bake()
        model.save(options.output/(name+".glb"))


if __name__ == "__main__":
    main()

"""Build the original Pit 1 setting and assemble its attributed terracotta meshes."""
import argparse
from collections import defaultdict
from io import BytesIO
import json
import math
from pathlib import Path
import random
import struct

from PIL import Image, ImageFilter

PROJECT = Path(__file__).resolve().parents[1]


def subtract(a, b):
    return tuple(x - y for x, y in zip(a, b))


def cross(a, b):
    return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])


def normal(vector):
    size = math.sqrt(sum(value*value for value in vector))
    return tuple(value/size for value in vector) if size else (0, 1, 0)


def linear(value):
    value /= 255
    return value / 12.92 if value < .04045 else ((value + .055) / 1.055) ** 2.4


def color(hexadecimal):
    return [linear(int(hexadecimal[i:i+2], 16)) for i in (0, 2, 4)]


def surface_texture(seed, layered, contrast=1):
    rng = random.Random(seed)
    size = 320
    rough = Image.new("L", (size, size))
    rough.putdata([rng.randint(91, 243) for _ in range(size*size)])
    broad = Image.new("L", (16, 16))
    broad.putdata([rng.randint(117, 247) for _ in range(256)])
    broad = broad.resize((size, size), Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(3))
    pixels = []
    for i, (grain, patch) in enumerate(zip(rough.getdata(), broad.getdata())):
        x, y = i % size, i // size
        strata = 14 * math.sin(y*.21 + math.sin(x*.021)*1.9) if layered else 0
        value = max(92, min(252, int((grain*.23 + patch*.76 + strata + 24 - 222) * contrast + 222)))
        pixels.append((value, int(value*.955), int(value*.899)))
    texture = Image.new("RGB", (size, size))
    texture.putdata(pixels)
    output = BytesIO()
    texture.save(output, "JPEG", quality=87, optimize=True)
    return output.getvalue()


class Gltf:
    def __init__(self):
        self.buffer = bytearray()
        self.data = dict(asset=dict(version="2.0", generator="City Traces · Pit 1"),
                         scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], materials=[],
                         bufferViews=[], accessors=[], images=[], textures=[], samplers=[{
                             "magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497,
                         }])
        self.triangles = 0

    def add(self, folder, entry):
        items = self.data[folder]
        items.append(entry)
        return len(items) - 1

    def view(self, data, target=None):
        self.buffer.extend(bytes(-len(self.buffer) % 4))
        view = dict(buffer=0, byteOffset=len(self.buffer), byteLength=len(data))
        if target is not None:
            view["target"] = target
        self.buffer.extend(data)
        return self.add("bufferViews", view)

    def texture(self, payload):
        image = self.add("images", dict(mimeType="image/jpeg", bufferView=self.view(payload)))
        return self.add("textures", dict(source=image, sampler=0))

    def material(self, name, hex_value, roughness=.85, texture=None, emission=None, both=False):
        data = dict(baseColorFactor=color(hex_value) + [1], metallicFactor=0, roughnessFactor=roughness)
        if texture is not None:
            data["baseColorTexture"] = dict(index=texture)
        asset = dict(name=name, pbrMetallicRoughness=data, doubleSided=both)
        if emission:
            asset["emissiveFactor"] = color(emission)
        return self.add("materials", asset)

    def vectors(self, rows, unit, bounds=False):
        values = [value for row in rows for value in row]
        asset = dict(bufferView=self.view(struct.pack("<%sf" % len(values), *values), 34962),
                     type=unit, componentType=5126, count=len(rows))
        if bounds:
            asset["min"] = [min(axis) for axis in zip(*rows)]
            asset["max"] = [max(axis) for axis in zip(*rows)]
        return self.add("accessors", asset)

    def mesh(self, name, positions, normals, uvs, indices, material):
        limit = max(indices)
        width = "H" if limit < 65536 else "I"
        component = 5123 if width == "H" else 5125
        vertex_index = self.add("accessors", dict(
            bufferView=self.view(struct.pack("<" + str(len(indices)) + width, *indices), 34963),
            type="SCALAR", componentType=component, count=len(indices), min=[min(indices)], max=[limit]))
        attributes = dict(POSITION=self.vectors(positions, "VEC3", True),
                          NORMAL=self.vectors(normals, "VEC3"),
                          TEXCOORD_0=self.vectors(uvs, "VEC2"))
        return self.add("meshes", dict(name=name, primitives=[dict(
            attributes=attributes, indices=vertex_index, material=material, mode=4)]))

    def place(self, name, mesh, point=(0,0,0), turn=0, size=1):
        node = self.add("nodes", dict(name=name, mesh=mesh, translation=point,
                                     rotation=[0, math.sin(turn/2), 0, math.cos(turn/2)], scale=[size]*3))
        self.data["scenes"][0]["nodes"].append(node)
        accessor = self.data["meshes"][mesh]["primitives"][0]["indices"]
        self.triangles += self.data["accessors"][accessor]["count"] // 3

    def save(self, output):
        self.buffer.extend(bytes(-len(self.buffer) % 4))
        self.data["buffers"] = [dict(byteLength=len(self.buffer))]
        header = json.dumps(self.data, separators=(",", ":")).encode()
        header += b" " * (-len(header) % 4)
        output.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(header) + len(self.buffer))
                           + struct.pack("<I4s", len(header), b"JSON") + header
                           + struct.pack("<I4s", len(self.buffer), b"BIN\0") + self.buffer)
        print(output, len(self.data["nodes"]), "nodes,", self.triangles, "rendered triangles,", output.stat().st_size, "bytes")


class Environment:
    def __init__(self, gltf):
        self.gltf = gltf
        self.batch = defaultdict(lambda: ([], [], []))

    def face(self, tone, vertices, mapping="floor"):
        positions, normals, uvs = self.batch[tone]
        for corner in range(1, len(vertices)-1):
            a,b,c = vertices[0], vertices[corner], vertices[corner+1]
            n = normal(cross(subtract(b, a), subtract(c, a)))
            for x, y, z in (a,b,c):
                positions.append((x,y,z))
                normals.append(n)
                uvs.append((z*.46, y*.65) if mapping == "earth" else (x*.47, z*.47))

    def box(self, tone, x, y, z, width, height, length):
        a,b = x-width/2, x+width/2
        c,d = y-height/2, y+height/2
        e,f = z-length/2, z+length/2
        self.face(tone, [(a,d,e),(a,d,f),(b,d,f),(b,d,e)])
        self.face(tone, [(a,c,e),(b,c,e),(b,c,f),(a,c,f)])
        self.face(tone, [(a,c,f),(b,c,f),(b,d,f),(a,d,f)], "earth")
        self.face(tone, [(a,c,e),(a,d,e),(b,d,e),(b,c,e)], "earth")
        self.face(tone, [(a,c,e),(a,c,f),(a,d,f),(a,d,e)], "earth")
        self.face(tone, [(b,c,e),(b,d,e),(b,d,f),(b,c,f)], "earth")

    def girder(self, tone, x1, y1, x2, y2, z, thickness=.13, depth=.3):
        length = math.hypot(y2-y1, x2-x1)
        nx, ny = (y2-y1)*thickness/length/2, -(x2-x1)*thickness/length/2
        sides = [(x1+nx,y1+ny), (x2+nx,y2+ny), (x2-nx,y2-ny), (x1-nx,y1-ny)]
        front = [(x,y,z + depth/2) for x,y in sides]
        back = [(x,y,z - depth/2) for x,y in sides]
        self.face(tone, front)
        self.face(tone, back[::-1])
        for i in range(4):
            j=(i+1)%4
            self.face(tone, [front[j],front[i],back[i],back[j]])

    def bake(self):
        for material, (positions, normals, uvs) in self.batch.items():
            name = self.gltf.data["materials"][material]["name"]
            mesh = self.gltf.mesh(name, positions, normals, uvs, list(range(len(positions))), material)
            self.gltf.place(name, mesh)


def build_environment(gltf):
    earth_texture = gltf.texture(surface_texture(307, True))
    grain_texture = gltf.texture(surface_texture(111, False))
    mat = {
        "floor": gltf.material("Excavation ground", "A17D5A", texture=grain_texture),
        "earth": gltf.material("Rammed earth · worn strata", "9E7752", texture=earth_texture, both=True),
        "earthtop": gltf.material("Broken ridge cap", "AA835A", texture=grain_texture, both=True),
        "dark": gltf.material("Deep earthen seams", "6F5138", texture=earth_texture, both=True),
        "brick": [gltf.material("Paving " + str(i+1), tone, texture=grain_texture)
                  for i,tone in enumerate(("8B6D58","927358","9D7D61","806454","765B49"))],
        "walk": gltf.material("Concrete viewing deck", "78746D", texture=grain_texture),
        "roof": gltf.material("Roof sheeting", "C4C1B7", both=True, emission="393530"),
        "beam": gltf.material("Steel trusses", "827A70", both=True),
        "wall": gltf.material("Exhibition hall plaster", "969B96"),
        "window": gltf.material("Clerestory panes", "D2E4E5", emission="90A7AA"),
        "rail": gltf.material("Balustrade", "58534E"),
        "timber": gltf.material("Exposed timber remnants", "624A37", texture=earth_texture),
    }
    g = Environment(gltf)
    rng = random.Random(5819)
    g.box(mat["floor"], 0,-.34,-21, 42,.64,70)
    for channel in (-11.3,-7.55,-3.8,0,3.8,7.55,11.3):
        points = []
        for index in range(71):
            z = 1.1 - index*.66
            px = channel+rng.uniform(-.11,.11)
            height = 1.18+rng.uniform(-.09,.16)
            points.append([z,px,height,rng.uniform(.49,.80)])
        for i in range(len(points)-1):
            c,n = points[i:i+2]
            z,x,h,w = c
            z2,x2,h2,w2 = n
            g.face(mat["earthtop"], [(x-w,h,z),(x2-w2,h2,z2),(x2+w2,h2,z2),(x+w,h,z)])
            for side in (-1,1):
                base = (x+side*(w+.36),.0,z)
                base2 = (x2+side*(w2+.36),.0,z2)
                middle = (x+side*(w+.12),h*.51,z)
                middle2 = (x2+side*(w2+.12),h2*.51,z2)
                top,end = (x+side*w,h,z),(x2+side*w2,h2,z2)
                g.face(mat["earth"], [base,base2,middle2,middle], "earth")
                g.face(mat["earth"] if i%9 else mat["dark"], [middle,middle2,end,top], "earth")
        z,x,h,w = points[0]
        g.face(mat["earth"], [(x-w-.38,0,z),(x+w+.38,0,z),(x+w,h,z),(x-w,h,z)], "earth")
    for center in (-9.40,-5.64,-1.91,1.89,5.67,9.46):
        for row in range(79):
            z = 1.4 - row*.56
            for col in range(4):
                x = center +(col-1.5)*.62 + (.07 if row%2 else 0)
                g.box(rng.choice(mat["brick"]), x,-.012+rng.uniform(-.006,.006),z, .59,.082,.53)
        for i in range(10):
            g.box(mat["timber"],center+rng.choice((-1.12,1.12)),.053,-2.4-rng.random()*41,
                  rng.uniform(.22,.48),.109,rng.uniform(.38,1.35))
    # Viewing bridge sits above the excavated surface, with a clear sightline on the near end.
    g.box(mat["walk"],0,2.45,10.95,38,.92,7.1)
    g.box(mat["earth"],0,1.13,8.25,33,2.48,2.3)
    for index in range(55):
        x = -18.75 + index*.695
        g.box(mat["walk"],x,2.923,10.95,.675,.032,7.096)
    for x in [i*1.5 for i in range(-11,12)]:
        g.box(mat["rail"],x,3.325,7.58,.052,.83,.065)
    for y in (3.15,3.51,3.73):
        g.box(mat["rail"],0,y,7.58,33,.044,.065)
    # Side walls, window strips, and curved roof behind the excavated area.
    for x in (-16.1,16.1):
        g.box(mat["wall"],x,4.85,-20.0,.61,10.2,64)
        for z in range(-50, 15, 4):
            g.box(mat["window"], x-math.copysign(.34,x),8.22,z,.053,2.08,2.66)
            g.box(mat["beam"], x-math.copysign(.38,x),8.22,z,.052,2.24,.118)
            g.box(mat["beam"], x-math.copysign(.38,x),8.22,z,.052,.114,2.80)
        for z in range(-50, 17, 7):
            g.box(mat["beam"],x-math.copysign(.42,x),4.91,z,.30,10.18,.33)
    for z in (-51.8,12.9):
        g.box(mat["wall"],0,6.93,z,32.25,14.0,.49)
        for x in (-12,-8,-4,0,4,8,12):
            g.box(mat["window"],x,7.9,z-math.copysign(.255,z),2.65,2.50,.048)
            g.box(mat["beam"],x,7.9,z-math.copysign(.30,z),.115,2.60,.053)
    roof = [(-16.1+32.2*i/16, 9.77+4.67*math.sin(math.pi*i/16)) for i in range(17)]
    for (ax,ay),(bx,by) in zip(roof,roof[1:]):
        g.face(mat["roof"], [(ax,ay,13.3),(bx,by,13.3),(bx,by,-52),(ax,ay,-52)])
    for z in range(-51,14,5):
        for (ax,ay),(bx,by) in zip(roof,roof[1:]):
            g.girder(mat["beam"],ax,ay-.04,bx,by-.04,z)
            g.girder(mat["beam"],ax,ay-.54,bx,by-.54,z,.085,.14)
            g.girder(mat["beam"],ax,ay-.54,bx,by-.04,z,.042,.095)
    for x,y in roof[1:-1:2]:
        g.box(mat["beam"],x,y-.13,-19.3,.088,.095,65.35)
    for z in [-42,-32,-22,-12,-2,8]:
        for x in (-8,0,8):
            g.box(mat["beam"],x,10.79,z,1.0,.12,.22)
            g.box(mat["window"],x,10.72,z,.91,.055,.162)
    g.bake()


def load_sculpture(path):
    source = json.loads(path.read_text())
    points = list(zip(*(iter(source["positions"]),)*3))
    mins = [min(values) for values in zip(*points)]
    maxs = [max(values) for values in zip(*points)]
    center = [(lo+hi)/2 for lo,hi in zip(mins,maxs)]
    scale = 1.77/(maxs[1]-mins[1])
    points = [((x-center[0])*scale,(y-mins[1])*scale,(z-center[2])*scale) for x,y,z in points]
    indices = source["indices"]
    normals = [[0.0]*3 for _ in points]
    for a,b,c in zip(*(iter(indices),)*3):
        direction = cross(subtract(points[b],points[a]),subtract(points[c],points[a]))
        for i in (a,b,c):
            for axis,val in enumerate(direction):
                normals[i][axis] += val
    return points, [normal(n) for n in normals], indices


def assemble_formation(gltf, sources):
    texture = gltf.texture(surface_texture(453, False, .27))
    names = ("guard","officer","infantry")
    shades = ("A88C73","A29686","AB927F")
    candidates = {}
    for name, shade in zip(names, shades):
        clay = gltf.material(name + " · aged terracotta", shade, roughness=.92, texture=texture)
        for lod in ("near","mid","far"):
            points,normals,indices = load_sculpture(sources / (name + "-" + lod + ".json"))
            uv = [((x+z*.71)*1.53, y*1.43) for x,y,z in points]
            candidates[(name,lod)] = gltf.mesh(name + " " + lod, points,normals,uv,indices,clay)

    rng = random.Random(4142)
    count = 0
    for column, center in enumerate((-9.40,-5.64,-1.91,1.89,5.67,9.46)):
        for row in range(13):
            for line in (-1,1):
                x = center + line*.61 + rng.uniform(-.074,.074)
                z = -1.30-row*2.36 + rng.uniform(-.13,.13)
                lod = "near" if abs(x)<3 and row==0 else "mid" if row<4 else "far"
                archetype = names[(column + row + (line+1)//2) % len(names)]
                angle = {"guard":0, "officer":math.pi, "infantry":-math.pi/2}[archetype]
                gltf.place(f"Warrior {count+1:03d}", candidates[(archetype,lod)],
                           (x,.023,z), angle + rng.uniform(-.048,.045), rng.uniform(.96,1.03))
                count += 1
    print("Terracotta figures:", count)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decoded_mesh_directory",type=Path)
    parser.add_argument("--output",type=Path,default=PROJECT/"app/src/main/assets/scenes/pit-one.glb")
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    gltf=Gltf()
    build_environment(gltf)
    assemble_formation(gltf,args.decoded_mesh_directory)
    gltf.save(args.output)


if __name__ == "__main__":
    main()

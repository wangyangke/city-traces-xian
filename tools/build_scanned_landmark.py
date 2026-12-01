"""Convert a textured photographic reconstruction to a self-contained scene GLB."""

import argparse
from collections import Counter
from io import BytesIO
import math
from pathlib import Path
import random

from PIL import Image

from build_pit import Gltf


def read_obj(path):
    source = {"v": [], "vn": [], "vt": []}
    vertices = {}
    indices = []
    with path.open(encoding="utf-8") as file:
        for line in file:
            pieces = line.split()
            if not pieces:
                continue
            kind, values = pieces[0], pieces[1:]
            if kind in source:
                source[kind].append(tuple(map(float, values)))
            elif kind == "f":
                polygon = []
                for point in values:
                    tokens = tuple(map(int, point.split("/")))
                    if len(tokens) != 3 or not all(tokens):
                        raise ValueError("Expected textured faces with explicit normals")
                    position, uv, normal = (index-1 if index>0 else len(source[key])+index
                                             for index,key in zip(tokens,("v","vt","vn")))
                    vertex = (position, uv, normal)
                    polygon.append(vertices.setdefault(vertex, len(vertices)))
                for i in range(1, len(polygon)-1):
                    indices.extend((polygon[0], polygon[i], polygon[i+1]))
    if not indices:
        raise ValueError("The source contains no textured geometry")
    return ([source["v"][p] for p,_,_ in vertices],
            [source["vn"][n] for _,_,n in vertices],
            [(source["vt"][t][0], 1-source["vt"][t][1]) for _,t,_ in vertices], indices)


def main_component(positions, normals, uv, indices):
    # OBJ splits vertices at UV seams, so connect by position before dropping floating fragments.
    points = {}
    welded = [points.setdefault(tuple(round(c*100_000) for c in position),len(points)) for position in positions]
    representatives = list(range(len(points)))

    def root(vertex):
        while representatives[vertex]!=vertex:
            representatives[vertex] = representatives[representatives[vertex]]
            vertex = representatives[vertex]
        return vertex

    for i in range(0,len(indices),3):
        a,b,c = (welded[index] for index in indices[i:i+3])
        root_a = root(a)
        representatives[root(b)] = root_a
        representatives[root(c)] = root_a
    components = [root(vertex) for vertex in welded]
    main = Counter(components).most_common(1)[0][0]
    kept = [index for index in indices if components[index]==main]
    ordered = list(dict.fromkeys(kept))
    remap = {index:i for i,index in enumerate(ordered)}
    print(f"{(len(indices)-len(kept))//3} triangles removed from detached scan fragments")
    return ([positions[index] for index in ordered], [normals[index] for index in ordered],
            [uv[index] for index in ordered], [remap[index] for index in kept])


def without_scan_outlier(positions, indices, box):
    if box is None:
        return indices
    lo, hi = box[:3], box[3:]
    kept = []
    for i in range(0,len(indices),3):
        face = indices[i:i+3]
        center = [sum(positions[index][axis] for index in face)/3 for axis in range(3)]
        if not all(low<=value<=high for low,value,high in zip(lo,center,hi)):
            kept.extend(face)
    return kept


def encode_jpeg(image, quality=92):
    output = BytesIO()
    image.save(output, format="JPEG", quality=quality, optimize=True)
    return output.getvalue()


def embedded_jpeg(path, limit):
    with Image.open(path) as image:
        pixels = image.convert("RGB")
        pixels.thumbnail((limit, limit), Image.Resampling.LANCZOS)
        return encode_jpeg(pixels, 93)


def panorama_direction(u, v):
    yaw = (u-.5) * 2 * math.pi
    pitch = (.5-v) * math.pi
    return math.sin(yaw)*math.cos(pitch), math.sin(pitch), -math.cos(yaw)*math.cos(pitch)


def captured_color(gltf, name, image):
    texture = gltf.texture(image)
    material = gltf.material(name, "000000", both=True)
    gltf.data["materials"][material].update(emissiveTexture={"index":texture}, emissiveFactor=[1,1,1])
    return material


def sphere(gltf, name, material, center, radius):
    circles, sectors = 32, 64
    points, normals, uv, indices = [], [], [], []
    for i in range(circles+1):
        for j in range(sectors+1):
            u,v = j/sectors,i/circles
            normal = panorama_direction(u,v)
            points.append(tuple(c+n*radius for c,n in zip(center,normal)))
            normals.append(tuple(-n for n in normal))
            uv.append((u,v))
    for i in range(circles):
        for j in range(sectors):
            a = i*(sectors+1)+j
            b = a+sectors+1
            if i:
                indices.extend((a,b,a+1))
            if i<circles-1:
                indices.extend((a+1,b,b+1))
    gltf.place(name, gltf.mesh(name, points, normals, uv, indices, material))


def photographic_stage(gltf, ground_height):
    # Keep the space beyond the captured mesh quiet and legible from the fixed viewpoints.
    width,height = 1024,512
    horizon, zenith = (218,224,221),(126,165,200)
    pixels = []
    for y in range(height):
        elevation = 1-2*y/(height-1)
        height_mix = max(0,elevation)**.53
        for x in range(width):
            azimuth = 2*math.pi*x/width
            cloud_floor = .33 + .061*math.sin(4*azimuth) + .026*math.cos(11*azimuth)
            streak = max(0,1-abs(elevation-cloud_floor)/.09)
            cloud = .15*streak*(.55+.45*math.sin(3*azimuth+2*elevation)**2)
            pixels.append(tuple(round((a+(b-a)*height_mix)*(1-cloud)+244*cloud)
                                for a,b in zip(horizon,zenith)))
    sky = Image.new("RGB",(width,height))
    sky.putdata(pixels)
    sphere(gltf, "Open sky", captured_color(gltf,"Daylight background",encode_jpeg(sky)), (0,0,40), 475)

    rng = random.Random(841)
    ground = Image.new("RGB",(512,512))
    surface = (158,152,140)
    ground_pixels = []
    for j in range(512):
        z = -370+775*j/511
        for i in range(512):
            x = -390+780*i/511
            distance = math.hypot(x,z-23)
            blend = min(1,max(0,(distance-35)/255))
            haze = blend*blend*(3-2*blend)
            grain = rng.uniform(-6,6)*(1-haze)
            ground_pixels.append(tuple(round(a+(b-a)*haze+grain) for a,b in zip(surface,horizon)))
    ground.putdata(ground_pixels)
    material = captured_color(gltf, "Paving beyond capture", encode_jpeg(ground))
    corners = [(-390,ground_height,-370),(-390,ground_height,405),
               (390,ground_height,405),(390,ground_height,-370)]
    gltf.place("Paving beyond capture", gltf.mesh("Low-contrast background paving", corners, [(0,1,0)]*4,
                                                  [(0,0),(0,1),(1,1),(1,0)],[0,1,2,0,2,3],material))


def make_scene(source, atlas, output, name, origin, scale, yaw, texture_size, ground_height, interior, omit_box):
    positions, normals, uv, indices = read_obj(source)
    indices = without_scan_outlier(positions,indices,omit_box)
    positions, normals, uv, indices = main_component(positions,normals,uv,indices)
    angle = math.radians(yaw)
    cosine, sine = math.cos(angle), math.sin(angle)
    ox, oy, oz = origin

    def rotate(x, y, z):
        return x*cosine+z*sine, y, -x*sine+z*cosine

    positions = [rotate((x-ox)*scale,(y-oy)*scale,(z-oz)*scale) for x,y,z in positions]
    normals = [rotate(x,y,z) for x,y,z in normals]
    gltf = Gltf()
    gltf.data["asset"].update(generator="City Traces · FUNES photogrammetry import",
                              copyright="Fengze Cao and Yixuan Xie / FUNES.WORLD, CC BY-NC 4.0")
    gltf.data["samplers"][0].update(wrapS=33071, wrapT=33071)
    # The atlas already contains on-location lighting. Emission preserves the captured colors.
    material = captured_color(gltf, "Captured surface color", embedded_jpeg(atlas,texture_size))
    gltf.place(name, gltf.mesh(name, positions, normals, uv, indices, material))
    if ground_height is not None:
        photographic_stage(gltf,ground_height)
    if interior is not None:
        photo = captured_color(gltf, "Interior photographed panorama", embedded_jpeg(interior,6144))
        sphere(gltf, "Pagoda interior capture", photo, (0,-185,0), 12)
    gltf.save(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("atlas", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--name", required=True)
    parser.add_argument("--origin", type=float, nargs=3, default=(0,0,0))
    parser.add_argument("--scale", type=float, default=1)
    parser.add_argument("--yaw", type=float, default=0)
    parser.add_argument("--texture-size", type=int, default=4096)
    parser.add_argument("--ground-height", type=float)
    parser.add_argument("--interior", type=Path)
    parser.add_argument("--omit-box", type=float, nargs=6, metavar=("XMIN","YMIN","ZMIN","XMAX","YMAX","ZMAX"),
                        help="Exclude a measured scan artifact outside the site, in source coordinates")
    args = parser.parse_args()
    make_scene(args.source,args.atlas,args.output,args.name,args.origin,args.scale,args.yaw,args.texture_size,
               args.ground_height,args.interior,args.omit_box)


if __name__ == "__main__":
    main()

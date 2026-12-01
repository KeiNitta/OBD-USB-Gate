"""Generate the R9 enclosure in Blender. Dimensions and STL units are mm."""
from pathlib import Path
import math
import sys

import bpy
import bmesh
from mathutils import Vector

OUT = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
OUT.mkdir(parents=True, exist_ok=True)

CASE_X, CASE_Y = 75.0, 90.0
BASE_H, LID_H = 25.0, 2.6
CASE_CORNER_R, EXPOSED_EDGE_R = 5.0, 0.8
WALL, FLOOR = 5.6, 2.6
PCB_X, PCB_Y, PCB_Z = 7.0, 7.0, 5.9
PCB_HOLES = [(4, 4), (57, 4), (4, 52), (57, 52)]
LID_HOLES = [(4.2, 4.2), (70.8, 4.2), (4.2, 85.8), (70.8, 85.8)]
PILOT_D = 2.15

# Face centres measured along their respective walls. Confirm openings from parts.
MALE_X, MALE_Y, FEMALE_CENTER = 41.0, 74.5, 32.0
MALE_POST_X = (17.0, 65.0)
MALE_POST_TOP = 6.6
CLAMP_DROP, CLAMP_T = 1.1, 2.6
MALE_OPENING = (38.8, 15.2)
FEMALE_OPENING = (37.2, 18.0)
OBD_CENTER_Z, OBD_CORNER = 14.6, 1.5
PANEL_WIDTH, PANEL_H, PANEL_T = 47.0, 20.3, 2.4
WINDOW_WIDTH, WINDOW_FLOOR = 43.0, 5.2
GROOVE_WIDTH, GROOVE_DEPTH, GROOVE_FLOOR = 47.5, 2.9, 4.4
USB_CENTER_Y = PCB_Y + 56.0 - 14.0
USB_OPENING_W, USB_OPENING_BOTTOM, USB_OPENING_TOP = 16.0, 5.5, 15.2
EPS = .04

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = .001
scene.unit_settings.length_unit = "MILLIMETERS"

def select(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

def cube(name, center, size):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return obj

def rounded_shell_blank(name, z0, z1, fillet_at_bottom=False, fillet_at_top=False):
    # Keep the mating seam square. The other horizontal edge gets a roundover.
    segments = 6
    r = EXPOSED_EDGE_R
    profile = []
    if fillet_at_bottom:
        for step in range(segments+1):
            a = math.pi*step/(2*segments)
            profile.append((z0+r*(1-math.cos(a)), r*(1-math.sin(a))))
    else:
        profile.append((z0,0))
    if fillet_at_top:
        for step in range(segments+1):
            a = math.pi*step/(2*segments)
            profile.append((z1-r+r*math.sin(a), r*(1-math.cos(a))))
    else:
        profile.append((z1,0))

    corners = ((CASE_X-CASE_CORNER_R,CASE_Y-CASE_CORNER_R,0),
               (CASE_CORNER_R,CASE_Y-CASE_CORNER_R,90),
               (CASE_CORNER_R,CASE_CORNER_R,180),
               (CASE_X-CASE_CORNER_R,CASE_CORNER_R,270))
    per_corner = 13
    ring_size = 4*per_corner
    vertices = []
    for z,inset in profile:
        radius = CASE_CORNER_R-inset
        for x,y,start in corners:
            for step in range(per_corner):
                a = math.radians(start+90*step/(per_corner-1))
                vertices.append((x+radius*math.cos(a),y+radius*math.sin(a),z))
    top = (len(profile)-1)*ring_size
    faces = [tuple(reversed(range(ring_size))),tuple(range(top,top+ring_size))]
    for j in range(len(profile)-1):
        lo,hi = j*ring_size,(j+1)*ring_size
        for k in range(ring_size):
            nxt = (k+1)%ring_size
            faces.append((lo+k,lo+nxt,hi+nxt,hi+k))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    return obj

def cylinder(name, x, y, z0, z1, diameter):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=diameter/2,
        depth=z1-z0, location=(x,y,(z0+z1)/2))
    obj = bpy.context.object
    obj.name = name
    return obj

def cut(obj, tool, operation="DIFFERENCE"):
    select(obj)
    modifier = obj.modifiers.new("Solid operation", "BOOLEAN")
    modifier.solver = "EXACT"
    modifier.operation = operation
    modifier.object = tool
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(tool, do_unlink=True)

def box_cut(obj, x0, y0, z0, x1, y1, z1):
    tool = cube("Cut", ((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),
                (x1-x0,y1-y0,z1-z0))
    cut(obj, tool)

base = rounded_shell_blank("R9 lower enclosure",0,BASE_H,fillet_at_bottom=True)
box_cut(base, WALL, WALL, FLOOR, CASE_X-WALL, CASE_Y-WALL, BASE_H+EPS)

for x,y in PCB_HOLES:
    x += PCB_X
    y += PCB_Y
    cut(base, cylinder("PCB post",x,y,FLOOR-.18,PCB_Z,6.0), "UNION")
    cut(base, cylinder("PCB pilot",x,y,FLOOR-.45,PCB_Z+EPS,PILOT_D))

for x,y in LID_HOLES:

    cut(base, cylinder("Lid pilot",x,y,BASE_H-6,BASE_H+EPS,PILOT_D))

def window(side, center):
    for width,z,sliding in ((WINDOW_WIDTH,WINDOW_FLOOR,False),
                            (GROOVE_WIDTH,GROOVE_FLOOR,True)):
        lo,hi = center-width/2, center+width/2
        offset = (WALL-GROOVE_DEPTH)/2 if sliding else -EPS
        depth = GROOVE_DEPTH if sliding else WALL+2*EPS
        if side == "north":
            box_cut(base,lo,CASE_Y-offset-depth,z,hi,CASE_Y-offset,BASE_H+EPS)
        else:
            box_cut(base,CASE_X-offset-depth,lo,z,CASE_X-offset,hi,BASE_H+EPS)

window("east", FEMALE_CENTER)
box_cut(base, -EPS, USB_CENTER_Y-USB_OPENING_W/2, USB_OPENING_BOTTOM,
        WALL+EPS, USB_CENTER_Y+USB_OPENING_W/2, USB_OPENING_TOP)

lid = rounded_shell_blank("R9 cover",BASE_H,BASE_H+LID_H,fillet_at_top=True)
for x,y in LID_HOLES:
    cut(lid,cylinder("Cover through-hole",x,y,BASE_H-EPS,BASE_H+LID_H+EPS,2.8))

def engrave_cover():
    letters = {
        "O": ("01110","11011","10001","10001","10001","11011","01110"),
        "B": ("11110","10001","10001","11110","10001","10001","11110"),
        "D": ("11110","10001","10001","10001","10001","10001","11110"),
        "U": ("10001","10001","10001","10001","10001","10001","01110"),
        "S": ("01111","10000","10000","01110","00001","00001","11110"),
        "W": ("10001","10001","10001","10101","10101","11011","10001"),
        "I": ("11111","00100","00100","00100","00100","00100","11111"),
        "T": ("11111","00100","00100","00100","00100","00100","00100"),
        "C": ("01111","10000","10000","10000","10000","10000","01111"),
        "H": ("10001","10001","10001","11111","10001","10001","10001"),
    }
    text = "OBD USB SWITCH"
    pitch, diameter, depth = .70, .52, .45
    centre = (len(text)*6-2)/2
    z0 = BASE_H+LID_H-depth
    z1 = BASE_H+LID_H+EPS
    sides = 12
    vertices, faces = [], []
    for idx,ch in enumerate(text):
        for row,pattern in enumerate(letters.get(ch,())):
            for col,bit in enumerate(pattern):
                if bit != "1":
                    continue
                x = CASE_X/2+(idx*6+col-centre)*pitch
                y = CASE_Y/2+(3-row)*pitch
                offset = len(vertices)
                for z in (z0,z1):
                    for i in range(sides):
                        theta=2*math.pi*i/sides
                        vertices.append((x+diameter/2*math.cos(theta),y+diameter/2*math.sin(theta),z))
                bottom = list(range(offset,offset+sides))
                top = list(range(offset+sides,offset+2*sides))
                faces.extend((tuple(reversed(bottom)),tuple(top)))
                for i in range(sides):
                    j=(i+1)%sides
                    faces.append((bottom[i],bottom[j],top[j],top[i]))
    mesh = bpy.data.meshes.new("Dot matrix recesses")
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    tool = bpy.data.objects.new("Engraving tool",mesh)
    scene.collection.objects.link(tool)
    cut(lid,tool)

engrave_cover()
LED_CENTER_X, LED_CENTER_Y, LED_HOLE_D = 20.0, 17.0, 3.1
cut(lid,cylinder("Panel LED hole",LED_CENTER_X,LED_CENTER_Y,BASE_H-EPS,BASE_H+LID_H+EPS,LED_HOLE_D))

def opening_tool(width, height, radius, center_z):
    pts = []
    for cx,cz,start in ((width/2-radius,height/2-radius,0),
                         (-width/2+radius,height/2-radius,90),
                         (-width/2+radius,-height/2+radius,180),
                         (width/2-radius,-height/2+radius,270)):
        for step in range(9):
            angle = math.radians(start+step*90/8)
            pts.append((cx+radius*math.cos(angle),cz+radius*math.sin(angle)+center_z))
    n = len(pts)
    h = PANEL_T/2 + EPS
    vertices = [(x,y,z) for y in (-h,h) for x,z in pts]
    faces = [tuple(range(n)),tuple(reversed(range(n,n*2)))]
    faces += [(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)]
    mesh = bpy.data.meshes.new("OBD opening")
    mesh.from_pydata(vertices,[],faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    tool = bpy.data.objects.new("Rounded panel opening",mesh)
    scene.collection.objects.link(tool)
    return tool

def panel(name, opening, side, center):
    mid_z = GROOVE_FLOOR+PANEL_H/2
    obj = cube(name,(0,0,mid_z),(PANEL_WIDTH,PANEL_T,PANEL_H))
    cut(obj,opening_tool(*opening,OBD_CORNER,OBD_CENTER_Z))
    if side == "north":
        obj.location.x, obj.location.y = center, CASE_Y-WALL/2
    else:
        obj.rotation_euler.z = math.pi/2
        obj.location.x, obj.location.y = CASE_X-WALL/2, center
    return obj

def floor_cut_at(obj,x,y,z,depth):
    tool = opening_tool(*MALE_OPENING,OBD_CORNER,0)
    tool.scale.y = depth/(PANEL_T+2*EPS)
    tool.rotation_euler.x = math.pi/2
    tool.location = (x,y,z)
    cut(obj,tool)

floor_cut_at(base,MALE_X,MALE_Y,FLOOR/2,FLOOR+2*EPS)
for x in MALE_POST_X:
    cut(base,cylinder("J1 retaining boss",x,MALE_Y,FLOOR-.2,MALE_POST_TOP,5.6),"UNION")
    cut(base,cylinder("J1 M2.5 pilot",x,MALE_Y,FLOOR+.25,MALE_POST_TOP+EPS,PILOT_D))

def make_clamp(x,inward):
    bar=cube("J1 retaining clip",(x+inward*2.1,MALE_Y,MALE_POST_TOP+CLAMP_T/2),
             (9.2,8.4,CLAMP_T))
    lip=cube("Flange bearing surface",(x+inward*4.85,MALE_Y,MALE_POST_TOP-CLAMP_DROP/2+.07),
             (3.7,8.4,CLAMP_DROP+.14))
    cut(bar,lip,"UNION")
    cut(bar,cylinder("M2.5 clearance",x,MALE_Y,MALE_POST_TOP-EPS,MALE_POST_TOP+CLAMP_T+EPS,2.8))
    return bar

left_clip = make_clamp(MALE_POST_X[0],1)
right_clip = make_clamp(MALE_POST_X[1],-1)
female = panel("Carista OBD removable panel",FEMALE_OPENING,"east",FEMALE_CENTER)
gauge = cube("J1 trial opening plate",(103,18,FLOOR/2),(50,26,FLOOR))
floor_cut_at(gauge,103,18,FLOOR/2,FLOOR+2*EPS)

def material(name, rgba):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgba,1)
    return m

shell_color = material("Blue grey enclosure",(.16,.26,.34))
panel_color = material("OBD panels",(.24,.52,.55))
for part in (base,lid):
    part.data.materials.append(shell_color)
for part in (left_clip,right_clip,female,gauge):
    part.data.materials.append(panel_color)

def weld_boolean_edges(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.0002)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(obj.data)
    bm.free()
def check_mesh(obj):
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    assert len(bm.verts) and all(edge.is_manifold for edge in bm.edges),obj.name
    assert bm.calc_volume(signed=True)>0,obj.name
    todo=set(bm.verts)
    stack=[todo.pop()]
    while stack:
        vertex=stack.pop()
        for edge in vertex.link_edges:
            other=edge.other_vert(vertex)
            if other in todo:
                todo.remove(other)
                stack.append(other)
    assert not todo,obj.name
    bm.free()

def print_stl(obj,name,rotation_x=None):
    clone=obj.copy()
    clone.data=obj.data.copy()
    scene.collection.objects.link(clone)
    if rotation_x is not None:
        clone.rotation_euler=(rotation_x,0,0)
    bpy.context.view_layer.update()
    points=[clone.matrix_world @ vert.co for vert in clone.data.vertices]
    clone.location-=Vector(tuple(min(point[i] for point in points) for i in range(3)))
    select(clone)
    bpy.ops.wm.stl_export(filepath=str(OUT/f"{name}.stl"),export_selected_objects=True,
                           apply_modifiers=True,global_scale=1.0,ascii_format=False)
    bpy.data.objects.remove(clone,do_unlink=True)

parts = [
    (base,"R9_base",None),(lid,"R9_lid",None),
    (female,"R9_carista_panel",math.pi/2),
    (left_clip,"R9_J1_clip_left",math.pi),(right_clip,"R9_J1_clip_right",math.pi),
    (gauge,"R9_J1_fit_gauge",None),
]
for obj,name,flat in parts:
    weld_boolean_edges(obj)
    check_mesh(obj)
    print_stl(obj,name,flat)
bpy.data.objects.remove(gauge,do_unlink=True)

# Save an editable assembly. Lid is assembled by default.
for obj in (base,lid,left_clip,right_clip,female):
    obj["units"] = "mm"
    obj["revision"] = "R9 enclosure prototype"
select(base)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            area.spaces.active.region_3d.view_distance=170
            area.spaces.active.region_3d.view_location=(38,45,12)
            area.spaces.active.region_3d.view_rotation=(0.787,0.467,0.203,0.342)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"Carista_R9_case.blend"))

# Preview the parts, lifting the lid to expose the support and cable area.
lid.location.z += 31
lid.location.y += 14
def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.object.camera_add(location=(145,163,150))
camera=bpy.context.object
aim(camera,(35,53,25))
camera.data.type="ORTHO"
camera.data.ortho_scale=158
camera.data.clip_end=1000
scene.camera=camera
scene.render.engine="BLENDER_WORKBENCH"
sh=scene.display.shading
sh.light="STUDIO"
sh.color_type="MATERIAL"
sh.show_cavity=True
sh.cavity_type="BOTH"
sh.show_shadows=True
sh.background_type="WORLD"
scene.world.color=(.22,.22,.22)
scene.render.resolution_x=1100
scene.render.resolution_y=920
scene.render.resolution_percentage=100
scene.render.filepath=str(OUT/"preview.png")
bpy.ops.render.render(write_still=True)



# Underside preview, looking at the vehicle-facing opening.
lid.location.z -= 31
lid.location.y -= 14
camera.location=(128,161,-160)
aim(camera,(38,47,8))
scene.render.filepath=str(OUT/"preview_bottom.png")
bpy.ops.render.render(write_still=True)

"""
GRB Modding Helper - a Blender add-on.

Puts a "GRB" tab in the 3D viewport sidebar (press N) with the checks that
decide whether a mesh will survive the trip into Ghost Recon: Breakpoint, plus
one-click versions of the two operations you'll actually repeat.

Install: Blender > Edit > Preferences > Add-ons > the v dropdown, top right >
Install from Disk... > pick this file > tick the checkbox.

Then press N in the 3D viewport and click the GRB tab.

Nothing here touches your GRB install. It only looks at what's open in Blender.

Background: tools/blender/README.md and docs/10-meshes-and-skeletons.md in the
GRB Modding Knowledgebase.
"""

bl_info = {
    "name": "GRB Modding Helper",
    "author": "GRB Modding Knowledgebase",
    "version": (1, 1, 0),
    "blender": (3, 2, 0),            # Mesh.color_attributes arrived in 3.2
    "location": "View3D > Sidebar (N) > GRB",
    "description": "Mesh checks and weight transfer for Ghost Recon: Breakpoint modding",
    "category": "Object",
}

import bpy
import bmesh
from bpy.props import (BoolProperty, EnumProperty, IntProperty, StringProperty,
                       PointerProperty)
from bpy.types import Operator, Panel, PropertyGroup
from bpy_extras.io_utils import ExportHelper

WEIGHT_EPS = 1e-5

# A GRB mesh keeps at most 4 UV sets: ATK's importer reads TEXCOORD_0..4, then
# its GRB branch nulls TEXCOORD_4 before the vertex format is chosen (ATK 1.3.1
# AnvilGLTF.MeshFromGLTF; docs/10-meshes-and-skeletons.md). ATK's GLB export
# pads every mesh to 5 UV sets, so a mesh fresh out of ATK shows 5 here: the
# fifth is padding, dropped again on import. glTF carries 4 bone influences
# per JOINTS set.
MAX_UV_SETS = 4
ATK_GLB_UV_SETS = 5
MAX_INFLUENCES = 4


# --------------------------------------------------------------------------
# stored results
# --------------------------------------------------------------------------

class GRBAnalysis(PropertyGroup):
    """Where the expensive per-vertex pass parks its answers."""
    valid: BoolProperty(default=False)
    analyzed_object: StringProperty(default="")
    max_influences: IntProperty(default=0)
    unweighted: IntProperty(default=0)
    bones_used: IntProperty(default=0)
    over_limit: IntProperty(default=0)


class GRBSettings(PropertyGroup):
    with_colors: BoolProperty(
        name="Also copy vertex colors",
        description="GRB reads vertex colors. A weight transfer alone leaves "
                    "the donor's colors behind, which is the classic "
                    "corrupted-shading import",
        default=True)
    with_uvs: BoolProperty(
        name="Also copy UVs",
        description="Overwrites the target's own UV layout with the donor's",
        default=False)
    vert_mapping: EnumProperty(
        name="Mapping",
        description="How the new mesh's vertices find the old mesh's",
        items=[
            ('POLYINTERP_NEAREST', "Nearest face (smooth)",
             "Blends across the nearest face. Best default"),
            ('NEAREST', "Nearest vertex",
             "Straight nearest-vertex copy. Try this if the smooth one smears"),
            ('POLY_NEAREST', "Nearest face (flat)",
             "Nearest face, no blending"),
        ],
        default='POLYINTERP_NEAREST')


# --------------------------------------------------------------------------
# the expensive pass
# --------------------------------------------------------------------------

def analyze(obj):
    """Count bone influences per vertex. O(vertices), so it lives behind a button."""
    mesh = obj.data
    max_inf = 0
    unweighted = 0
    over = 0
    used = set()

    for v in mesh.vertices:
        live = [g for g in v.groups if g.weight > WEIGHT_EPS]
        n = len(live)
        if n > max_inf:
            max_inf = n
        if n == 0:
            unweighted += 1
        if n > MAX_INFLUENCES:
            over += 1
        for g in live:
            used.add(g.group)

    return {"max_influences": max_inf, "unweighted": unweighted,
            "bones_used": len(used), "over_limit": over}


class GRB_OT_analyze(Operator):
    bl_idname = "grb.analyze"
    bl_label = "Check Weights"
    bl_description = ("Count bone influences per vertex and find vertices with "
                      "no weight at all")
    bl_options = {'REGISTER'}

    @classmethod
    def poll(cls, context):
        obj = context.active_object
        return obj is not None and obj.type == 'MESH'

    def execute(self, context):
        obj = context.active_object
        res = analyze(obj)
        a = context.scene.grb_analysis
        a.valid = True
        a.analyzed_object = obj.name
        a.max_influences = res["max_influences"]
        a.unweighted = res["unweighted"]
        a.bones_used = res["bones_used"]
        a.over_limit = res["over_limit"]

        if res["unweighted"]:
            self.report({'WARNING'},
                        "%d vertices have no weight - they will not deform"
                        % res["unweighted"])
        else:
            self.report({'INFO'}, "Every vertex is weighted")
        return {'FINISHED'}


class GRB_OT_select_unweighted(Operator):
    """Jump into Edit Mode with the problem vertices already selected."""
    bl_idname = "grb.select_unweighted"
    bl_label = "Select Unweighted"
    bl_description = ("Enter Edit Mode with every vertex that has no bone "
                      "weight selected, so you can see where the gaps are")
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        obj = context.active_object
        return (obj is not None and obj.type == 'MESH'
                and len(obj.vertex_groups) > 0)

    def execute(self, context):
        obj = context.active_object

        bad = set()
        for v in obj.data.vertices:
            if not any(g.weight > WEIGHT_EPS for g in v.groups):
                bad.add(v.index)

        if not bad:
            self.report({'INFO'}, "Nothing to select - every vertex is weighted")
            return {'CANCELLED'}

        if context.mode != 'EDIT_MESH':
            bpy.ops.object.mode_set(mode='EDIT')
        context.tool_settings.mesh_select_mode = (True, False, False)

        bm = bmesh.from_edit_mesh(obj.data)
        bm.verts.ensure_lookup_table()
        for v in bm.verts:
            v.select = v.index in bad
        bm.select_flush(False)
        bmesh.update_edit_mesh(obj.data)

        self.report({'WARNING'}, "Selected %d unweighted vertices" % len(bad))
        return {'FINISHED'}


# --------------------------------------------------------------------------
# the north-star operation
# --------------------------------------------------------------------------

class GRB_OT_transfer_weights(Operator):
    """Copy weight painting from the active object onto the other selected one."""
    bl_idname = "grb.transfer_weights"
    bl_label = "Transfer Weights to Selected"
    bl_description = ("Copy the ACTIVE mesh's weight painting onto the other "
                      "selected mesh. Select your new mesh first, then "
                      "shift-select the vanilla garment last so it is active")
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        sel = [o for o in context.selected_objects if o.type == 'MESH']
        act = context.active_object
        return (len(sel) == 2 and act is not None and act.type == 'MESH'
                and len(act.vertex_groups) > 0)

    def execute(self, context):
        settings = context.scene.grb_settings
        src = context.active_object
        dst = next(o for o in context.selected_objects
                   if o.type == 'MESH' and o is not src)

        for g in list(dst.vertex_groups):
            dst.vertex_groups.remove(g)

        def transfer(data_type, loop_domain):
            kwargs = {
                "data_type": data_type,
                "use_create": True,
                "layers_select_src": 'ALL',
                "layers_select_dst": 'NAME',
                "mix_mode": 'REPLACE',
                "use_object_transform": True,
            }
            if loop_domain:
                kwargs["loop_mapping"] = 'POLYINTERP_NEAREST'
            else:
                kwargs["vert_mapping"] = settings.vert_mapping
            bpy.ops.object.data_transfer(**kwargs)

        transfer('VGROUP_WEIGHTS', False)
        done = ["weights"]

        if settings.with_colors and src.data.color_attributes:
            transfer('COLOR_CORNER', True)
            done.append("colors")
        if settings.with_uvs and src.data.uv_layers:
            transfer('UV', True)
            done.append("UVs")

        # Hook the new mesh to the same rig, or it still will not move in game.
        arm = next((m.object for m in src.modifiers
                    if m.type == 'ARMATURE' and m.object), None)
        if arm is None and src.parent and src.parent.type == 'ARMATURE':
            arm = src.parent
        if arm is not None:
            if not any(m.type == 'ARMATURE' for m in dst.modifiers):
                mod = dst.modifiers.new(name="Armature", type='ARMATURE')
                mod.object = arm
            dst.parent = arm
            dst.matrix_parent_inverse = arm.matrix_world.inverted()

        res = analyze(dst)
        a = context.scene.grb_analysis
        a.valid = True
        a.analyzed_object = dst.name
        a.max_influences = res["max_influences"]
        a.unweighted = res["unweighted"]
        a.bones_used = res["bones_used"]
        a.over_limit = res["over_limit"]

        total = len(dst.data.vertices)
        covered = total - res["unweighted"]
        pct = (100.0 * covered / total) if total else 0.0

        msg = "Copied %s: %d groups, %.1f%% of vertices weighted" % (
            " + ".join(done), len(dst.vertex_groups), pct)
        self.report({'WARNING'} if res["unweighted"] else {'INFO'}, msg)
        return {'FINISHED'}


#: ATK reads colour set n from the first of COLOR_n, COL.00n, _COLOR_n, _COL.00n
#: it finds, for n = 0..4 (ATK 1.3.1 AnvilGLTF.GetVertexColor); GRB keeps 0..2.
ATK_COLOUR_SETS = 5


class atk_colour_sets:  # same as tools/blender/_inside.py; the add-on is one file
    """
    While exporting, lay out each mesh's colour attributes where ATK reads them.

    Blender 4.2+ glTF export lost `export_colors`. Its replacement writes only
    the active colour, or (with "all vertex colors", the default) a fake white
    COLOR_0/COLOR_1 in front of the real ones - and ATK takes COLOR_n before
    _COLOR_n, so it imported white (Blender 5.2.1, 2026-12-01). Inside this
    block attribute 0 is the active and render colour, exported as COLOR_0, and
    attributes 1..4 are named _COLOR_1.._COLOR_4, which `export_attributes`
    writes under exactly that name. Names, the active colour and the render
    colour are put back on exit, whatever happens.
    """

    def __init__(self, meshes):
        self.meshes = [m for m in meshes if len(m.color_attributes)]
        self.undo = []

    @staticmethod
    def _rename(ca, old, new):
        for i, nm in enumerate(old):                 # via temp names: no collisions
            ca[nm].name = "GRBTMP%d" % i
        for i, nm in enumerate(new):
            ca["GRBTMP%d" % i].name = nm

    def __enter__(self):
        for me in self.meshes:
            ca = me.color_attributes
            old = [a.name for a in ca][:ATK_COLOUR_SETS]
            new = ["GRB_COLOR_0"] + ["_COLOR_%d" % i for i in range(1, len(old))]
            others = {a.name for a in me.attributes} - set(old)
            clash = sorted(others & (set(new) | {"GRBTMP%d" % i for i in range(len(old))}))
            if clash:                                # checked before anything is renamed
                self.__exit__(None, None, None)
                raise RuntimeError("%s: another attribute is already named %s; rename it "
                                   "and export again" % (me.name, ", ".join(clash)))
            active = ca.active_color.name if ca.active_color else None
            render = getattr(ca, "default_color_name", None)
            self._rename(ca, old, new)
            self.undo.append((me, new, old, active, render))
            ca.active_color = ca[new[0]]
            if render is not None:
                ca.default_color_name = new[0]
        return self

    def __exit__(self, *exc):
        for me, new, old, active, render in reversed(self.undo):
            ca = me.color_attributes
            self._rename(ca, new, old)
            if active is not None:
                ca.active_color = ca[active]
            if render is not None:
                ca.default_color_name = render
        self.undo = []
        return False


class GRB_OT_export_glb(Operator, ExportHelper):
    """Export to GLB with the settings ATK expects."""
    bl_idname = "grb.export_glb"
    bl_label = "Export GLB for ATK"
    bl_description = ("Export the scene to GLB with tangents, vertex colors and "
                      "every UV set switched on - what ATK wants on import")

    filename_ext = ".glb"
    filter_glob: StringProperty(default="*.glb", options={'HIDDEN'})

    # ATK reads GLB positions as they are and writes them the same way (ATK 1.3.1
    # AnvilGLTF, decompiled 2026-12-01). Blender turns a GLB on import, and +Y Up
    # turns it back: import -> export is an identity on positions (Blender 5.2.1,
    # 2026-12-01). So +Y Up suits anything lined up with a donor imported from
    # ATK's GLB; a mesh modelled upright in GRB's frame (z = height) needs it off.
    export_yup: BoolProperty(
        name="+Y Up",
        description=("On: for a mesh lined up with a donor imported from ATK's GLB "
                     "(undoes Blender's import turn). Off: for a mesh modelled upright "
                     "in GRB's own frame, z = height"),
        default=True)
    # Selected-only drops the skin unless the armature is selected too, so this
    # adds the armatures of the selected meshes before exporting.
    use_selection: BoolProperty(
        name="Selected only",
        description=("Export the selected objects and the armatures they are skinned "
                     "to. Off exports the whole scene: delete the vanilla garment first"),
        default=False)

    def execute(self, context):
        added = []
        if self.use_selection:
            for ob in list(context.selected_objects):
                if ob.type != 'MESH':
                    continue
                rigs = [m.object for m in ob.modifiers
                        if m.type == 'ARMATURE' and m.object is not None]
                if ob.parent is not None and ob.parent.type == 'ARMATURE':
                    rigs.append(ob.parent)
                for rig in rigs:
                    if not rig.select_get():
                        rig.select_set(True)
                        added.append(rig)
        wanted = {
            "filepath": self.filepath,
            "export_format": 'GLB',
            "export_yup": self.export_yup,
            "export_texcoords": True,
            "export_normals": True,
            "export_tangents": True,
            "export_colors": True,                   # Blender < 4.2; dropped where gone
            "export_vertex_color": 'ACTIVE',         # 4.2+: with atk_colour_sets below
            "export_all_vertex_colors": False,       # True writes fake white sets first
            "export_active_vertex_color_when_no_material": True,
            "export_attributes": True,               # carries _COLOR_1.._COLOR_4
            "export_skins": True,
            "export_all_influences": True,
            "export_materials": 'EXPORT',
            "use_selection": self.use_selection,
        }
        try:
            known = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
            wanted = {k: v for k, v in wanted.items() if k in known}
        except Exception:
            pass
        meshes = ({o.data for o in context.scene.objects if o.type == 'MESH'}
                  if "export_vertex_color" in wanted else ())
        try:
            with atk_colour_sets(meshes):
                bpy.ops.export_scene.gltf(**wanted)
        except RuntimeError as exc:                  # a name clash, reported before any rename
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        finally:
            for rig in added:                 # leave the selection as it was
                rig.select_set(False)
        self.report({'INFO'}, "Wrote %s (%s, %s)" % (
            self.filepath, "+Y Up" if self.export_yup else "Z up, as modelled",
            "selection + rigs" if self.use_selection else "whole scene"))
        return {'FINISHED'}


# --------------------------------------------------------------------------
# the panel
# --------------------------------------------------------------------------

class GRB_PT_main(Panel):
    bl_label = "GRB Mesh Check"
    bl_idname = "GRB_PT_main"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "GRB"

    def draw(self, context):
        layout = self.layout
        obj = context.active_object

        if obj is None or obj.type != 'MESH':
            layout.label(text="Select a mesh", icon='INFO')
            return

        mesh = obj.data
        box = layout.box()
        box.label(text=obj.name, icon='MESH_DATA')

        # Cheap facts, live on every redraw.
        col = box.column(align=True)
        col.label(text="%s verts, %s faces" % (
            f"{len(mesh.vertices):,}", f"{len(mesh.polygons):,}"))

        n_uv = len(mesh.uv_layers)
        row = col.row()
        row.alert = (n_uv == 0 or n_uv > ATK_GLB_UV_SETS)
        if n_uv == 0 or n_uv > ATK_GLB_UV_SETS:   # none, or more than ATK reads
            row.label(text="UV sets: %d" % n_uv, icon='ERROR')
        elif n_uv > MAX_UV_SETS:                  # ATK's padding; GRB drops the 5th
            row.label(text="UV sets: %d (GRB keeps %d)" % (n_uv, MAX_UV_SETS), icon='INFO')
        else:
            row.label(text="UV sets: %d" % n_uv, icon='CHECKMARK')

        n_col = len(mesh.color_attributes)
        row = col.row()
        row.alert = (n_col == 0)
        row.label(text="Vertex colors: %d" % n_col,
                  icon='ERROR' if n_col == 0 else 'CHECKMARK')

        n_mat = len(mesh.materials)
        row = col.row()
        row.alert = (n_mat > 1)
        row.label(text="Materials: %d" % n_mat,
                  icon='ERROR' if n_mat > 1 else 'CHECKMARK')

        col.label(text="Vertex groups: %d" % len(obj.vertex_groups))

        # Expensive facts, behind a button.
        layout.separator()
        layout.operator("grb.analyze", icon='VIEWZOOM')

        a = context.scene.grb_analysis
        if a.valid and a.analyzed_object == obj.name:
            box = layout.box()
            box.label(text="Weight check", icon='GROUP_VERTEX')
            col = box.column(align=True)
            col.label(text="Bones actually used: %d" % a.bones_used)

            row = col.row()
            row.alert = a.max_influences > MAX_INFLUENCES
            row.label(text="Max influences/vertex: %d" % a.max_influences)
            if a.max_influences > MAX_INFLUENCES:
                col.label(text="glTF carries %d - %d verts over"
                               % (MAX_INFLUENCES, a.over_limit), icon='ERROR')

            row = col.row()
            row.alert = a.unweighted > 0
            row.label(text="Unweighted: %d" % a.unweighted,
                      icon='ERROR' if a.unweighted else 'CHECKMARK')
            if a.unweighted:
                box.operator("grb.select_unweighted", icon='RESTRICT_SELECT_OFF')
        elif a.valid:
            layout.label(text="(results are for %s)" % a.analyzed_object,
                         icon='INFO')


class GRB_PT_transfer(Panel):
    bl_label = "Weight Transfer"
    bl_idname = "GRB_PT_transfer"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "GRB"
    bl_parent_id = "GRB_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        s = context.scene.grb_settings

        box = layout.box()
        box.scale_y = 0.7
        box.label(text="1. Click your NEW mesh", icon='DOT')
        box.label(text="2. Shift-click the vanilla one", icon='DOT')
        box.label(text="   (it goes last = active)", icon='BLANK1')

        layout.prop(s, "vert_mapping", text="")
        layout.prop(s, "with_colors")
        layout.prop(s, "with_uvs")

        layout.separator()
        row = layout.row()
        row.scale_y = 1.4
        row.operator("grb.transfer_weights", icon='MOD_VERTEX_WEIGHT')

        if not GRB_OT_transfer_weights.poll(context):
            layout.label(text="Need exactly 2 meshes selected,", icon='INFO')
            layout.label(text="active one carrying the weights.", icon='BLANK1')


class GRB_PT_export(Panel):
    bl_label = "Export"
    bl_idname = "GRB_PT_export"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "GRB"
    bl_parent_id = "GRB_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        layout.operator("grb.export_glb", icon='EXPORT')
        box = layout.box()
        box.scale_y = 0.7
        box.label(text="Tangents, colors and every", icon='INFO')
        box.label(text="UV set switched on.", icon='BLANK1')
        box.label(text="+Y Up and Selected only are", icon='BLANK1')
        box.label(text="in the file dialog's sidebar.", icon='BLANK1')


# --------------------------------------------------------------------------

CLASSES = (
    GRBAnalysis, GRBSettings,
    GRB_OT_analyze, GRB_OT_select_unweighted, GRB_OT_transfer_weights,
    GRB_OT_export_glb,
    GRB_PT_main, GRB_PT_transfer, GRB_PT_export,
)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.grb_analysis = PointerProperty(type=GRBAnalysis)
    bpy.types.Scene.grb_settings = PointerProperty(type=GRBSettings)


def unregister():
    del bpy.types.Scene.grb_settings
    del bpy.types.Scene.grb_analysis
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()

import bpy,sys
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,20));a=bpy.context.object;a.scale=(100,50,40);bpy.ops.object.transform_apply(scale=True)
bpy.ops.mesh.primitive_cylinder_add(radius=10,depth=100,vertices=180,location=(24,0,20));c=bpy.context.object
m=a.modifiers.new("b","BOOLEAN");m.operation="DIFFERENCE";m.object=c;m.solver="EXACT"
bpy.context.view_layer.objects.active=a;bpy.ops.object.modifier_apply(modifier="b");bpy.data.objects.remove(c)
bpy.ops.wm.stl_export(filepath=sys.argv[-1])

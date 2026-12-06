import bpy,sys
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
g={"EXPORT_DIR":"/tmp/claude-0/-home-claude/65ae9821-2678-53f3-83c7-88bf473aa3ce/scratchpad/gearflower/stl"}
exec(open(sys.argv[-1]).read(),g)
print("REPORT",g["result_report"])
bpy.ops.wm.save_as_mainfile(filepath="/tmp/claude-0/-home-claude/65ae9821-2678-53f3-83c7-88bf473aa3ce/scratchpad/gearflower/gf.blend")

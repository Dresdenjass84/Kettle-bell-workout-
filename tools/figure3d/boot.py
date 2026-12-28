"""Turns on MPFB inside the bpy module. MPFB_SRC must point at mpfb2/src/mpfb."""
import bpy,os,addon_utils
def boot():
    d=bpy.utils.user_resource('EXTENSIONS',path='user_default',create=True);l=os.path.join(d,'mpfb')
    if not os.path.exists(l): os.symlink(os.path.abspath(os.environ['MPFB_SRC']),l)
    if hasattr(bpy.ops.extensions,'repo_refresh_all'): bpy.ops.extensions.repo_refresh_all()
    addon_utils.enable('bl_ext.user_default.mpfb',default_set=True)

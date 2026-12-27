"""Builds the mannequin (body shape + skeleton) and saves it as fig.blend in CLIP_WORK. Run once."""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
from boot import boot;boot()
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService
W=os.environ.get('CLIP_WORK',os.path.join(os.path.dirname(os.path.abspath(__file__)),'work'));os.makedirs(W,exist_ok=True)
md=TargetService.get_default_macro_info_dict()
md.update(gender=1.0,age=0.5,muscle=0.86,weight=0.42,height=0.55,proportions=0.8,cupsize=0.0,firmness=0.5)
b=HumanService.create_human(mask_helpers=False,detailed_helpers=True,extra_vertex_groups=True,feet_on_ground=True,scale=0.1,macro_detail_dict=md)
HumanService.add_builtin_rig(b,'default')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(W,'fig.blend'))

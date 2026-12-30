import sys,numpy as np
from PIL import Image
Image.fromarray(np.fromfile(sys.argv[1],'u1').reshape(2048,2048,3)).save(sys.argv[3]+'/luzmapa.png',optimize=False)
v=np.fromfile(sys.argv[2],'u1').reshape(6,192,256,3); v=v.transpose(1,0,2,3).reshape(192*6,256,3); Image.fromarray(v).save(sys.argv[3]+'/volumen.png')

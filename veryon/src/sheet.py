import sys,cv2,numpy as np
o,c,w=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); I=[cv2.resize(cv2.imread(p),(w,w*9//16),interpolation=cv2.INTER_AREA) for p in sys.argv[4:]]
I+=[np.zeros_like(I[0])]*(-len(I)%c); cv2.imwrite(o,np.vstack([np.hstack(I[i:i+c]) for i in range(0,len(I),c)]))

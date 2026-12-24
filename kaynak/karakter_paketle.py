# Kareleri karakter.js dosyasına paketler. ks/*.png ve ks.log (HAND satırları) karakter_model.py çıktısıdır.
import base64,io,json,glob,os,re
from PIL import Image
o={};t=0
for f in sorted(glob.glob('ks/*.png')):
    n=os.path.basename(f)[:-4];n=n if n.startswith(('l','mantar','zip','kayit','tel')) else 'd_'+n;b=io.BytesIO();Image.open(f).save(b,'WEBP',quality=80,alpha_quality=85,method=6);t+=b.tell();o[n]='data:image/webp;base64,'+base64.b64encode(b.getvalue()).decode()
H={}
for l in open('ks.log'):
    if l.startswith('HAND'):
        n,h=json.loads(l[5:])
        if n in('raise','chop','beam'):H[n]=[round(h['r'][0]/180,3),round(h['r'][1]/280,3)]
open('karakter.js','w').write('// Deniz, Limon ve fenerli el resimleri (3B modelden üretildi)\nwindow.KAR_EL='+json.dumps(H)+';\nwindow.KAR={\n'+',\n'.join(f'{k}:"{v}"' for k,v in o.items())+'\n};\n')
print(len(o),'kare',t//1024,'KB',H)

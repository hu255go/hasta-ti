# Agrupa suelos (bloques de 600 m) y fachadas en paquetes JSON base64: menos archivos y carga por zonas.
import base64,glob,json,os,collections
os.makedirs('data/p',exist_ok=True)
for f in glob.glob('data/p/*'): os.remove(f)
b=lambda f:base64.b64encode(open(f,'rb').read()).decode();S=collections.defaultdict(dict);F=collections.defaultdict(dict)
for f in glob.glob('data/s/*[0-9].webp'):
    k=os.path.basename(f)[:-5];x,z=map(int,k.split('_'));S[f'{x//3}_{z//3}'][k]=[b(f),b(f[:-5]+'m.webp')]
for f in glob.glob('data/f/*.webp'):
    k=os.path.basename(f)[:-5];F[int(k)%6][k]=b(f)
for k,v in S.items(): json.dump(v,open(f'data/p/s{k}.json','w'),separators=(',',':'))
for k,v in F.items(): json.dump(v,open(f'data/p/f{k}.json','w'),separators=(',',':'))
print(len(S),len(F),sum(os.path.getsize(f) for f in glob.glob('data/p/*'))/1e6)

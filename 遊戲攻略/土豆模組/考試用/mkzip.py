import zipfile,sys,os
src,out=sys.argv[1:3]
z=zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED)
for base in ['mods-unpacked/Pasha-AutoBattler','.import']:
    for r,_,fs in os.walk(os.path.join(src,base)):
        for f in fs:
            p=os.path.join(r,f); z.write(p,os.path.relpath(p,src).replace('\\','/'))
print(len(z.namelist())); z.close()

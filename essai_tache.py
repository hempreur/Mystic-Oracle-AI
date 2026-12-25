import sys,time,faulthandler; faulthandler.enable()
from PySide6.QtCore import QCoreApplication,QObject
from mystic_oracle.interface.outils_qt import Tache
app=QCoreApplication([]); p=QObject(); n=[0]
def ok(r): n[0]+=1
for k in range(6000):
    Tache(p,lambda s:(s(1),2)[1],progres=lambda v:None,reussie=ok).lancer()
    for _ in range(k%4): app.processEvents()
f=time.time()+10
while n[0]<6000 and time.time()<f: app.processEvents()
print('terminees',n[0],'restants',len(p.children()))

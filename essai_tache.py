import sys,time,faulthandler; faulthandler.enable()
from PySide6.QtCore import QEventLoop,QObject,QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest
from mystic_oracle.interface.outils_qt import Tache
mode=sys.argv[1]; app=QGuiApplication([]); p=QObject(); n=[0]
def ok(r): n[0]+=1
def attendre():
    if mode.startswith('qwait'): QTest.qWait(20)
    elif mode=='boucle':
        b=QEventLoop(); QTimer.singleShot(20,b.quit); b.exec()
    else:
        f=time.time()+.02
        while time.time()<f: app.processEvents(); time.sleep(.002)
for k in range(150):
    if mode!='qwait_seul': Tache(p,lambda s:time.sleep(.008),reussie=ok).lancer()
    attendre()
print(mode,'fini',n[0])

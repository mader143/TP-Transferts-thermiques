import numpy as np, pandas as pd
Di,De,Dso=0.150,0.183,0.283; kc,ki,ks,z=0.45,0.035,2.0,0.75
rho,cp,Lf=1000,4210,334e3; eps,sig=0.9,5.67e-8
Ai=np.pi*Di**2/4; Cp=rho*cp*Ai
Rp=np.log(De/Di)/(2*np.pi*kc); Ri=np.log(Dso/De)/(2*np.pi*ki)
Rs=np.arccosh(2*z/Dso)/(2*np.pi*ks)
TT=np.array([200,250,300]); NU=np.array([7.59e-6,11.44e-6,15.89e-6]); KK=np.array([18.1e-3,22.3e-3,26.3e-3]); PR=np.array([.737,.720,.707])
def hc(Tf,V,dT):
    nu=np.interp(Tf,TT,NU);k=np.interp(Tf,TT,KK);Pr=np.interp(Tf,TT,PR)
    if V>0:
        Re=V*Dso/nu
        Nu=0.3+0.62*Re**.5*Pr**(1/3)/(1+(0.4/Pr)**(2/3))**.25*(1+(Re/282000)**(5/8))**.8
    else:
        Ra=9.81/Tf*max(dT,1e-3)*Dso**3/nu**2*Pr
        Nu=(0.6+0.387*Ra**(1/6)/(1+(0.559/Pr)**(9/16))**(8/27))**2
    return Nu*k/Dso
def Rext(Tinf,V,Tw=273.15):
    Ts=Tinf
    for _ in range(200):
        h=hc((Ts+Tinf)/2,V,Ts-Tinf); hr=eps*sig*(Ts**2+Tinf**2)*(Ts+Tinf)
        Re_=1/((h+hr)*np.pi*Dso); Rin=Rp+Ri
        Tn=(Tw/Rin+Tinf/Re_)/(1/Rin+1/Re_)
        if abs(Tn-Ts)<1e-8: break
        Ts=Tn
    return Re_,h,hr,Ts
def window(Rarr,Tinf_c,T0=1.0):
    tau=Rarr*Cp; t0=tau*np.log((T0-Tinf_c)/(-Tinf_c)); tf=rho*Lf*Ai*Rarr/(-Tinf_c)
    return tau/3600,t0/3600,tf/3600,(t0+tf)/3600
print('Cprime',Cp,'Rp',Rp,'Ri',Ri,'Rs',Rs)
# enfoui
Rarr=Rp+Ri+Rs; print('ENFOUI Rarr',Rarr,window(Rarr,-19.1))
for zz in (0.5,1.0):
    print(' z',zz, window(Rp+Ri+np.arccosh(2*zz/Dso)/(2*np.pi*ks), -4.62-18.36*np.exp(-zz/3.168)))
print(' kiso 0.026', window(Rp+np.log(Dso/De)/(2*np.pi*0.026)+Rs,-19.1))
# hors sol cas
for name,T,V in [('cas1',-41.0,13/3.6),('cas2',-26.7,58/3.6)]:
    Re_,h,hr,Ts=Rext(T+273.15,V); Rarr=Rp+Ri+Re_
    print(name,'hc',h,'hr',hr,'Rext',Re_,'Rarr',Rarr,window(Rarr,T))
# toutes les heures
d=pd.read_excel(r'C:\Users\jasmi\Projets\TP-Transferts-thermiques\weather_data_52038.xlsx')
d=d.dropna(subset=['Temp (°C)','Wind Spd (km/h)'])
d=d[d['Temp (°C)']<-5]
res=[]
for T,W,dt in zip(d['Temp (°C)'],d['Wind Spd (km/h)'],d['Date/Time (LST)']):
    Re_,h,hr,Ts=Rext(T+273.15,W/3.6); w=window(Rp+Ri+Re_,T); res.append((w[3],w[1],T,W,dt,Re_))
res.sort(); print('pire heure hors sol',res[:3])
# courbe pour figure: T(t) enfoui et hors sol cas1
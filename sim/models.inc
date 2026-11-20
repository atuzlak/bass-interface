* bass-(inter)face - prototype v1 - shared models for the ngspice decks (2026-11-12)
* Behavioural macro-models written for this project from datasheet figures (no vendor models are
* reachable from the build sandbox).  They reproduce: gain-bandwidth, slew rate, input voltage and
* current noise, offset, output swing against the rails, open-loop output resistance and current limit.
* They do NOT reproduce the device's intrinsic THD (far below what these models show); "thd" results
* therefore prove the absence of clipping, slew limiting and current limiting, nothing more.

* --- generic op-amp: pins  in+ in- out v+ v-
* gbw [Hz], sr [V/s], en [V/rtHz], vos [V], hr = output headroom to each rail [V], ro [ohm], ilim [A]
.subckt OPAMP inp inn out vp vn gbw=16e6 sr=9e6 en=4.5e-9 vos=0 hr=0.8 ro=30 ilim=50m ib=10p
.param cc=10p
.param gm={2*3.14159265*gbw*cc}
.param imax={sr*cc}
Rn  nz 0 {en*en/1.656e-20}
En  inx inp nz 0 1
Vos iny inx {vos}
Ibp inp 0 {ib}
Ibn inn 0 {ib}
Bg  0 n1 I = {imax}*tanh({gm}*v(iny,inn)/{imax})
C1  n1 0 {cc}
R1  n1 0 {1e6/gm}
* integrator clamps (anti wind-up) at the output swing limits
Ehi nhi 0 vp 0 1
Vhi nhi nh2 {hr}
Dhi n1 nh2 DCLAMP
Elo nlo 0 vn 0 1
Vlo nl2 nlo {hr}
Dlo nl2 n1 DCLAMP
* second pole at 3 x GBW
E2  n2 0 n1 0 1
R2  n2 n3 1k
C2  n3 0 {1/(2*3.14159265*3*gbw*1k)}
* output stage: resistance ro, current limit ilim
Bo  0 out I = {ilim}*tanh((v(n3)-v(out))/({ro}*{ilim}))
Rq  vp vn 1meg
.model DCLAMP D(IS=1e-12 N=0.05 RS=0.1)
.ends

* --- LM393-type comparator, open-collector output, supply referenced to gnd:  in+ in- out gnd
.subckt COMP inp inn out gnd vos=0
Bsw out gnd I = 16m/(1+exp(min(max((v(inp,inn)-{vos})*1500,-40),40)))*tanh(max(v(out,gnd),0)/0.15)
Co out gnd 100p
Rin inp inn 100meg
.ends

* --- CJ431 / TL431 shunt reference, 2.495 V:  k a ref
.subckt REF431 k a ref vref=2.495
Rref ref a 1.25meg
Bamp n1 0 V = 1000*(v(ref,a)-{vref})
Rp  n1 n2 10k
Cp  n2 0 1.6n
Bout k a I = max(0, min(0.1, 1.0*v(n2))) * tanh(max(v(k,a),0)/0.3) + 0.2m*tanh(max(v(k,a),0)/0.5)
Ck  k a 20p
.ends

.model MMBT3904 NPN(IS=6.734f XTI=3 EG=1.11 VAF=74.03 BF=416.4 NE=1.259 ISE=6.734f IKF=66.78m XTB=1.5
+ BR=.7371 NC=2 ISC=0 IKR=0 RC=1 CJC=3.638p MJC=.3085 VJC=.75 FC=.5 CJE=4.493p MJE=.2593 VJE=.75
+ TR=239.5n TF=301.2p ITF=.4 VTF=4 XTF=2 RB=10)
* worst-case series resistance (review item S1)
.model MMBT3904HR NPN(IS=5f XTI=3 EG=1.11 VAF=74.03 BF=416.4 NE=1.259 ISE=6.734f IKF=66.78m XTB=1.5
+ BR=.7371 NC=2 ISC=0 IKR=0 RC=2 CJC=3.638p MJC=.3085 VJC=.75 FC=.5 CJE=4.493p MJE=.2593 VJE=.75
+ TR=239.5n TF=301.2p ITF=.4 VTF=4 XTF=2 RB=18)
* 2SC3326 muting transistor: high forward and reverse gain, ~1 ohm saturation
.model Q2SC3326 NPN(IS=40f BF=400 BR=150 VAF=100 RC=0.5 RE=0.2 RB=30 CJC=18p CJE=30p TF=1n TR=30n)
.model D1N4148 D(IS=2.52n RS=0.568 N=1.752 CJO=4p M=0.4 TT=20n BV=100 IBV=100u)
.model DSCH D(IS=1u RS=0.08 N=1.05 CJO=110p BV=40)
.model DZ5V1 D(IS=1n RS=5 N=1.6 BV=5.1 IBV=5m CJO=150p)
* MMBFJ113: VGS(off) -0.5 ... -3 V, IDSS >= 2 mA, rds(on) <= 100 ohm.  Three corners; HI and LO both have rds(on) = 100 ohm.
.model J113TYP NJF(VTO=-1.5 BETA=6m  LAMBDA=5m RD=8 RS=8 CGS=6p CGD=5p IS=5p PB=1)
.model J113HI  NJF(VTO=-3.0 BETA=2m  LAMBDA=5m RD=8 RS=8 CGS=6p CGD=5p IS=5p PB=1)
.model J113LO  NJF(VTO=-0.5 BETA=11.1m LAMBDA=5m RD=5 RS=5 CGS=6p CGD=5p IS=5p PB=1)

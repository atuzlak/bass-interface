* bass-(inter)face - prototype v1 (cost-first revision) - shared models for the ngspice decks (2026-11-20)
* Behavioural macro-models written for this project from datasheet figures (no vendor models are used).
* They reproduce: gain-bandwidth, slew rate, input voltage noise INCLUDING 1/f, offset, bias current, the INPUT
* COMMON-MODE RANGE (the limit of the follower stages, docs/02_architecture.md section 2), output swing against the
* rails as a function of load current, current limit, and the supply currents (the output current is drawn from
* the supply pins, so supply resistors and reservoirs see the real load).
* They do NOT reproduce the device's intrinsic THD (far below what these models show); "thd" results therefore
* prove the absence of clipping, slew limiting, common-mode limiting and current limiting, nothing more.
*
* --- generic op-amp: pins  in+ in- out v+ v-
* gbw [Hz], sr [V/s], en [V/rtHz] white noise, fc [Hz] 1/f corner, vos [V], ib [A] (positive = into the pin),
* hr = output headroom to each rail at no load [V], ro [ohm] (adds ro x I to the headroom), ilim [A],
* cmh / cml = input common-mode limits below V+ / above V- [V], iq [A] quiescent current per amplifier
*
* OPA1679 (TI SBOS855, read 2026-11-20): GBW 16 MHz, SR 9 V/us, 4.5 nV/rtHz at 1 kHz, 5.4 uVpp (0.82 uV RMS) from
*   20 Hz to 20 kHz -> modelled as 4.5 nV/rtHz white + 1/f with fc = 1.9 kHz, which integrates to 0.82 uV;
*   VCM (V-)+0.5 ... (V+)-2 V, VO (V-)+0.8 ... (V+)-0.8 V, ISC +/-50 mA, IQ 2 mA (2.5 max), IB 10 pA, VOS 0.5 / 2 mV.
.subckt OPAMP inp inn out vp vn gbw=16e6 sr=9e6 en=4.5e-9 fc=1.9k vos=0 hr=0.8 ro=30 ilim=50m ib=10p cmh=2.0 cml=0.5 iq=2m
.param cc=10p
.param gm={2*3.14159265*gbw*cc}
.param imax={sr*cc}
* white noise
Rn  nz 0 {en*en/1.656e-20}
* 1/f noise: flicker current of a diode at 1 mA (rd = 25.85 ohm) -> v^2 = en^2 * fc / f
Ifl 0 nfd 1m
Dfl nfd 0 DFLICK
Ifm 0 nfe 1m
Dfm nfe 0 DNOFL
.model DFLICK D(IS=1.5e-14 N=1 KF={en*en*fc/668.2/1m} AF=1)
.model DNOFL D(IS=1.5e-14 N=1)
* (the second, flicker-free diode only removes the DC; the two shot-noise sources add 0.65 nV/rtHz)
En  inx inp value={v(nz)+v(nfd)-v(nfe)}
Vos iny inx {vos}
Ibp inp 0 {ib}
Ibn inn 0 {ib}
* input common-mode range: the stage follows the input only between (V-)+cml and (V+)-cmh
Bcm icm 0 V = min(max(v(iny), v(vn)+{cml}), v(vp)-{cmh})
Bg  0 n1 I = {imax}*tanh({gm}*(v(icm)-v(inn))/{imax})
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
* output stage: resistance ro, current limit ilim; the current comes from the supply pins
Bio nio 0 V = {ilim}*tanh((v(n3)-v(out))/({ro}*{ilim}))
Bop vp out I = max(v(nio), 0)
Bon out vn I = max(-v(nio), 0)
Iq  vp vn {iq}
.model DCLAMP D(IS=1e-12 N=0.05 RS=0.1)
.ends

* --- NJM4556A (JRC / Nisshinbo data sheet Ver. 2011-06-08, read 2026-11-20):
*   supply +/-2 ... +/-18 V; GBW 8 MHz; SR 3 V/us; 10 nV/rtHz; VIO 0.5 / 6 mV; IB 50 / 500 nA; ICC 9 / 12 mA (both amplifiers);
*   output: +/-13.5 V typ, +/-12 V min into 2 kohm on +/-15 V (1.5 / 3 V from the rail);
*           +/-11 V typ, +/-10.5 V min into 150 ohm (73 mA: 4 / 4.5 V from the rail);
*           on a single 9 V supply: >= 7.5 V at 40 mA source (<= 1.5 V), <= 2.1 V at 40 mA sink.
*   Model: headroom 1.1 V + 25 ohm x I (2.1 V at 40 mA = the guaranteed sink figure, used for both polarities),
*   current limit 73 mA (typical; the headroom reaches 4.5 V there).  P_D: DIP-8 700 mW, DMP-8 300 mW at 25 C.
.subckt NJM4556 inp inn out vp vn vos=0 ib=-50n iq=4.5m hr=1.1 ro=25 ilim=73m
X1 inp inn out vp vn OPAMP gbw=8e6 sr=3e6 en=10e-9 fc=100 vos={vos} hr={hr} ro={ro} ilim={ilim} ib={ib} cmh=1.5 cml=1.5 iq={iq}
.ends

* --- TL072 (ST): GBW 3 MHz (4 typ), SR 13 V/us, 15 nV/rtHz, VIO 3 / 10 mV, IB 65 pA, ICC 1.4 / 2.5 mA per amplifier,
*   output +/-13.5 typ / +/-12 min on +/-15 V (10 kohm); input range down to (V-)+3 V
.subckt TL072 inp inn out vp vn vos=0
X1 inp inn out vp vn OPAMP gbw=3e6 sr=13e6 en=15e-9 fc=300 vos={vos} hr=1.5 ro=150 ilim=25m ib=65p cmh=0.5 cml=3 iq=1.4m
.ends

* --- LM393-type comparator, open-collector output, supply referenced to gnd:  in+ in- out gnd
.subckt COMP inp inn out gnd vos=0
Bsw out gnd I = 16m/(1+exp(min(max((v(inp,inn)-{vos})*1500,-40),40)))*tanh(v(out,gnd)/0.15)
Co out gnd 100p
Rin inp inn 100meg
.ends
* the same with its supply pin: the output transistor loses its drive below about 1.5 V of supply
.subckt COMPS inp inn out gnd vcc vos=0
Bsw out gnd I = 16m/(1+exp(min(max((v(inp,inn)-{vos})*1500,-40),40)))*tanh(v(out,gnd)/0.15)*(1/(1+exp(-(v(vcc,gnd)-1.6)*20)))
Co out gnd 100p
Rin inp inn 100meg
Rq vcc gnd 12k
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
* minimum-gain corner for the capacitance multiplier (hFE 100 at 10 mA, 60 at 50 mA)
.model MMBT3904LO NPN(IS=6.734f VAF=74 BF=110 NE=1.259 ISE=6.734f IKF=45m BR=.7 RC=1 CJC=3.6p CJE=4.5p TF=300p RB=10)
* SS8550 (CJ, Y2 class hFE 200 ... 350): typical and minimum-gain corner
.model SS8550 PNP(IS=5e-14 BF=260 VAF=50 IKF=0.8 NE=1.5 ISE=5f RB=5 RC=0.2 RE=0.1 CJE=45p CJC=25p TF=0.6n TR=60n)
.model SS8550LO PNP(IS=5e-14 BF=120 VAF=50 IKF=0.4 NE=1.5 ISE=5f RB=5 RC=0.2 RE=0.1 CJE=45p CJC=25p TF=0.6n TR=60n)
.model D1N4148 D(IS=2.52n RS=0.568 N=1.752 CJO=4p M=0.4 TT=20n BV=100 IBV=100u)
* BAV99: one diode of the pair (1.5 pF, same junction class as the 1N4148)
.model DBAV99 D(IS=2.52n RS=0.6 N=1.752 CJO=1.5p M=0.4 TT=6n BV=85 IBV=100u)
* B5819W Schottky
.model DSCH D(IS=1u RS=0.08 N=1.05 CJO=110p BV=40)
* red LED (1.75 V at 1 mA): stands for a panel LED in meter_detector.cir
.model DLEDR D(IS=1e-18 N=1.9 RS=8 CJO=20p BV=5 IBV=10u)
* AO3400A (30 V, 5.7 A N-MOSFET): RDS(on) 33 mohm at 4.5 V, 52 mohm at 2.5 V; VGS(th) 0.65 / 1.05 / 1.45 V at 250 uA;
* Ciss 630 pF, Coss 75 pF, Crss 50 pF at 15 V.  Typical and low-threshold corner (worst case for a floating gate).
* In this VDMOS model (Ksubthres = 0.1: 115 mV/decade) the 250 uA point lies 0.36 V below Vto, hence Vto = VGS(th) + 0.36 V.
.model AO3400A VDMOS(Vto=1.41 Kp=30 Lambda=0.02 Rd=12m Rs=8m Rg=3 Rb=20m Cgs=560p Cgdmax=300p Cgdmin=45p Cjo=120p Is=5p Ksubthres=0.1)
.model AO3400ALO VDMOS(Vto=1.01 Kp=30 Lambda=0.02 Rd=12m Rs=8m Rg=3 Rb=20m Cgs=560p Cgdmax=300p Cgdmin=45p Cjo=120p Is=5p Ksubthres=0.1)
* AO3401A (30 V, 4 A P-MOSFET): RDS(on) 50 mohm at -4.5 V; VGS(th) -0.5 / -0.9 / -1.3 V.  Typical and low-threshold corner.
.model AO3401A VDMOS(pchan Vto=-1.26 Kp=18 Lambda=0.02 Rd=20m Rs=15m Rg=6 Rb=30m Cgs=620p Cgdmax=350p Cgdmin=60p Cjo=150p Is=5p Ksubthres=0.1)
.model AO3401ALO VDMOS(pchan Vto=-0.86 Kp=18 Lambda=0.02 Rd=20m Rs=15m Rg=6 Rb=30m Cgs=620p Cgdmax=350p Cgdmin=60p Cjo=150p Is=5p Ksubthres=0.1)

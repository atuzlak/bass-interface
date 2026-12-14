"""Deck templates for sim/validation.  Netlists are taken from the schematic-phase decks in sim/ (which stay
unchanged) and from hardware/gen/design.py; component values are tokens (see core.render).

Chain = bass jack -> input network -> buffer U101A -> pad -> gain stage U101B -> Mix (fully BASS) -> mix follower
-> Volume (fully up) -> volume follower -> line output L (680 ohm, open mute pair, 100 pF) and headphone divider
-> NJM4556A -> 2 x 10 ohm -> open mute pair -> jack.  Side branches: DI hot leg, ADC ch1 / ch2 inputs (with the
PCM1808's digital high-pass as an ideal RC, as lf_response.cir does).

Test set-up (C-V02): generator source impedance, instrument cable capacitance, measurement cables, reference
interface input impedance, headphone loads and the 10:1 divider are FIX parts given by the Setup object.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

from .core import DRAW_KEYS, Unit, fmt

# Element and token names are the designators of hardware/bass-interface.kicad_sch (kicad-cli netlist export,
# checked by selftest.py).  Merged parts are 'lump.<first>_<last>', behavioural stand-ins 'model.*'; elements of the
# test set-up and of behavioural models have names that are not designators (Rgen, Rload_*, Cdec_*, B*, E*).
# LEGACY_DRAW_KEYS: name of each part in the attempt-1 decks; the Monte Carlo draw is keyed by it, so the renamed
# decks simulate exactly the same 100 units as the reviewed attempt-1 run (DECISIONS.md C-V11).
LEGACY_DRAW_KEYS = {
    # input sheet
    "C107": "C103", "C108": "C104", "C109": "C105",
    # DI hot leg
    "R509": "R511", "R510": "R512", "R511": "R513", "R512": "R514", "C506": "C504", "C505": "C503", "R513": "R515",
    # ADC dividers and coupling capacitors
    "R601": "R603", "R602": "R604", "C602": "C601", "R603": "R607", "R604": "R608", "C604": "C603",
    # mix / monitor sheet
    "R303": "R305", "R305": "R309", "R306": "R310", "C305": "C303", "R307": "R311",
    "R308": "R312", "R309": "R313", "C306": "C304", "R310": "R314", "U301C.vos": "U301B.vos",
    "U301C.noise": "U301B.noise",
    # line and headphone mute pairs, headphone right channel
    "C501": "C502", "C502": "C501", "C403": "C405", "C404": "C403", "C405": "C404", "R411": "R412", "R412": "R413",
    "lump.R415_R418": "R411", "lump.R419_R422": "R415", "lump.R401_R402": "R401", "lump.R408_R409": "R408",
    # power sheet
    "R708": "R716", "R709": "R717", "R711": "R720", "C722": "C721", "R712": "R722", "C725": "C724", "R713": "R724",
    "R714": "R725", "C731": "C730", "model.R_ss": "R718", "C715": "C716",
    # supervisor
    "U801.vref": "U803.vref", "U802A.vos": "U801.vos", "U802B.vos": "U802.vos", "U803A.vos": "U803.vos",
    "U803B.vos": "U804.vos",
}
DRAW_KEYS.update(LEGACY_DRAW_KEYS)


@dataclass
class Setup:
    rgen: float = 100.0          # ohm, source impedance of the reference interface output (generator)
    cable_pf: float = 300.0      # pF, instrument cable generator -> bass input (~3 m)
    out_cable_pf: float = 300.0  # pF, measurement cable device output -> reference input / load
    rin_ref: float = 10e3        # ohm, reference interface line input impedance
    cin_ref_pf: float = 100.0    # pF, reference interface input capacitance
    div_top: float = 9.1e3       # ohm, 10:1 divider headphone load -> reference input
    div_bot: float = 1.0e3

    def as_dict(self):
        return asdict(self)


# ------------------------------------------------------------------------------------------ rails
def rails(u: Unit) -> dict:
    """Supply rails of one unit.  Boost: 1.238 V x (1 + 82k / 13k) (04 section 2), reference 1.230 ... 1.246 V;
    raw negative rail = -(boost - 0.45 V) (-8.60 V typical, negative_rail.cir); filtered rails scale from the
    typical +8.27 / -7.87 V (rails.cir) with the raw rails; headphone rails = raw rail - 100 ohm x 9 mA."""
    vref = u.uniform("U704.vref", 1.230, 1.246, 1.238)
    r1 = u.tol("R", "R708", 82e3)
    r2 = u.tol("R", "R709", 13e3)
    vb = vref * (1 + r1 / r2)
    vbn = 1.238 * (1 + 82e3 / 13e3)
    vrn = -(vb - 0.447)
    return {"vrawp": vb, "vrawn": vrn, "vp": 8.27 * vb / vbn, "vn": -7.87 * (vb - 0.447) / (vbn - 0.447),
            "vhp": vb - 0.90, "vhn": vrn + 0.90, "kb": vb / vbn}


def _opa_noise(u: Unit, ref: str) -> str:
    """OPA1679 noise: between the data-sheet curve (4.0 nV/rtHz, 1/f corner 700 Hz) and the table figure
    (4.5 nV/rtHz, 1.9 kHz) - input_noise.cir runs both; here one draw t per amplifier (nominal = curve)."""
    t = u.uniform(ref + ".noise", 0.0, 1.0, 0.0)
    return f"en={fmt(4.0e-9 + 0.5e-9 * t)} fc={fmt(700 + 1200 * t)}"


def _opa(u: Unit, ref: str, nodes: str) -> str:
    vos = u.gauss(ref + ".vos", 0.5e-3, 2e-3)
    return f"X{ref} {nodes} OPAMP vos={fmt(vos)} {_opa_noise(u, ref)}"


# ------------------------------------------------------------------------------------------ chain
CHAIN = """\
.include @MODELS@
.param a=0 rpad=1g rsw=1g rl=300 rdil=600 amp=0.1 f0=1k rsrc=1m
.param rv101={POT:RV101:100k}
Vp vp 0 [[vp]]
Vn vn 0 [[vn]]
[[source]]
* --- input network (sheet input)
R101 tip 0 {R:R101:10meg}
R102 tip ina {R:R102:150}
C101 ina 0 {C:C101:100p}
C102 ina hiz {C:C102:100n}
R103 hiz hb1 {R:R103:1meg}
R104 hb1 hb2 {R:R104:1meg}
R105 hb2 0 {R:R105:1meg}
Cin hiz 0 8p
Q101 vp hiz hiz MMBT3904
Q102 hiz vn vn MMBT3904
[[x1]]
* --- loads on BUF_OUT: pad, DI hot leg, ADC ch2 divider
R106 buf pad {R:R106:680}
R107 pad padsw {R:R107:330}
Rpsw padsw 0 {rpad}
R509 buf dix {R:R509:1.5k}
R510 dix 0 {R:R510:300}
R511 dix 0 {R:R511:300}
R512 dix dihx {R:R512:47}
C506 dihx 0 {C:C506:100p}
C505 dihot dihx {CE:C505:47u}
R513 dihot 0 {R:R513:100k}
Rload_di dihot 0 {rdil}
R603 buf ad2 {R:R603:15k}
R604 ad2 0 {R:R604:5.6k}
C604 ad2 p2 {C:C604:2.2u}
Rp2 p2 0 60k
E2 d2 0 p2 0 1
Ch2 d2 q2 1u
Rh2 q2 0 174.9k
* --- gain stage
[[x2]]
Rgain_rv101 inv bass {a*rv101+1}
R108 inv bass {R:R108:220k}
C107 inv bass {C:C107:22p}
R109 inv gc {R:R109:680}
C108 gc 0 {CX:C108:100u}
C109 gc 0 {CX:C109:100u}
* --- loads on BASS: meter rectifier inputs, ADC ch1 divider, both Mix gangs
R201 bass 0 {R:R201:100k}
R203 bass 0 {R:R203:100k}
R601 bass ad1 {R:R601:6.2k}
R602 ad1 0 {R:R602:5.6k}
C602 ad1 p1 {C:C602:2.2u}
Rp1 p1 0 60k
E1 d1 0 p1 0 1
Ch1 d1 q1 1u
Rh1 q1 0 174.9k
* Mix (dual 100 k lin) fully at BASS; DAC outputs at 0 V behind 47 ohm, 10 k to ground
Rmix_end bass mixw 20
Rmix_l mixw dacl {POT:RV301A:100k}
R614 dacl 0 {R:R614:47}
R618 dacl 0 {R:R618:10k}
Rmix_r bass dacr {POT:RV301B:100k}
R615 dacr 0 {R:R615:47}
R619 dacr 0 {R:R619:10k}
R301 mixw 0 {R:R301:1meg}
[[x3]]
* Volume (dual 50 k log) fully up
Rvol_end mixl volw 20
Rvol_l volw 0 {POT:RV302A:50k}
R303 volw 0 {R:R303:1meg}
[[x4]]
* --- line output L: 680 ohm, open mute pair (driver line and source node at -7V8), 100 pF, cable, reference input
R501 vol line {R:R501:680}
MQ501 line g501 s501 AO3400A
MQ502 0 g501 s501 AO3400A
R502 g501 s501 {R:R502:1meg}
C501 g501 s501 {C:C501:10n}
R503 s501 vn {R:R503:100k}
D501 drvl g501 D1N4148
R819 drvl vn {R:R819:1meg}
C502 line 0 {C:C502:100p}
Ccl line 0 [[cout]]
Rref line 0 [[rref]]
Cref line 0 [[cref]]
* --- headphone gain divider (HIGH: shunt leg open, LOW: closed by the toggle)
R305 vol hpg {R:R305:6.8k}
R306 hpg hpgc {R:R306:2.2k}
C305 hpgc hpsw {CX:C305:100u}
R307 hpsw 0 {R:R307:1meg}
Rsw hpsw 0 {rsw}
C401 hpg 0 {C:C401:100p}
[[hpamp]]
"""

HPAMP_AC = """\
* --- headphone amplifier L (NJM4556A), ideal supplies for small-signal / noise runs
Vhpp vhpp 0 [[vhp]]
Vhpn vhpn 0 [[vhn]]
XU401A hpg nl ol vhpp vhpn NJM4556 vos=[[vos401]]
R401 ol fl {R:R401:6.8k}
R402 fl nl {R:R402:1.8k}
R403 nl 0 {R:R403:33k}
C402 ol nl {C:C402:22p}
R404 ol hp {R:R404:10}
R405 ol hp {R:R405:10}
MQ401 hp g401 s401 AO3400A
MQ402 0 g401 s401 AO3400A
R406 g401 s401 {R:R406:1meg}
C403 g401 s401 {C:C403:10n}
R407 s401 vn {R:R407:100k}
D401 drvh g401 D1N4148
R815 drvh vn {R:R815:1meg}
Rload_hp hp 0 {rl}
Chl hp 0 [[cout]]
Rdv1 hp hpd [[divtop]]
Rdv2 hpd 0 [[divbot]]
Rrefh hpd 0 [[rref]]
"""


def chain(u: Unit, setup: Setup, source: str, with_hp: bool, control: str) -> str:
    """source: 'gen' (generator + cable, sine amp / f0 params) or 'plug' (shorting / 10 k plug: Vgen + rsrc)."""
    r = rails(u)
    if source == "gen":
        src = (f"Vgen gen 0 dc 0 ac 1 sin(0 {{amp}} {{f0}})\nRgen gen cab {fmt(setup.rgen)}\n"
               f"Ccab cab 0 {fmt(setup.cable_pf * 1e-12)}\nVzin cab tip 0")
    else:
        src = "Vgen gen 0 dc 0 ac 1\nRsrc gen tip {rsrc}"
    hp = HPAMP_AC if with_hp else "Rhpdummy hpg 0 1e12"
    vos401 = u.gauss("U401A.vos", 0.5e-3, 6e-3)
    body = CHAIN.replace("[[hpamp]]", hp)
    from .core import render
    return render(
        "* bass-(inter)face prototype v1 - sim/validation chain deck (generated, do not edit)\n" + body +
        ".control\n" + control + "\n.endc\n.end\n", u,
        vp=r["vp"], vn=r["vn"], vhp=r["vhp"], vhn=r["vhn"], source=src,
        x1=_opa(u, "U101A", "hiz buf buf vp vn"),
        x2=_opa(u, "U101B", "pad inv bass vp vn"),
        x3=_opa(u, "U301A", "mixw mixl mixl vp vn"),
        x4=_opa(u, "U301C", "volw vol vol vp vn"),
        vos401=fmt(vos401),
        cout=setup.out_cable_pf * 1e-12, rref=setup.rin_ref, cref=setup.cin_ref_pf * 1e-12,
        divtop=setup.div_top, divbot=setup.div_bot)


# --- AC: frequency responses and small-signal levels.  Seven runs; each writes one data file.
AC_VECS = ("line hp q1 q2 dihot buf bass vol tip")
AC_RUNS = [  # name, a, rpad, rsw, rl, rdil
    ("r1", 0, "1g", "1g", 300, 600),     # gain 0, HIGH, 300 ohm: A7 gain-0, A8 300r-high, A9, A20, A1, A19, A2-min, A15-HIGH
    ("r2", 0, "1g", "1m", 32, 600),      # LOW, 32 ohm: A8 32r-low
    ("r3", 1, "1g", "1g", 300, 600),     # gain max: A7 gain-max, A2-max
    ("r4", 0, "1g", "1m", 300, 600),     # LOW into 300 ohm: A15-LOW
    ("r5", 0.15, "1g", "1g", 300, 600),  # half rotation (15A taper): A2-half
    ("r6", 0, "1m", "1g", 300, 600),     # pad on: A3
    ("r7", 0, "1g", "1g", 300, "1g"),    # DI unloaded: A20-level
]


def ac_control() -> str:
    lines = ["set wr_singlescale", "set wr_vecnames", "option numdgt=7"]
    for name, a, rpad, rsw, rl, rdil in AC_RUNS:
        lines += [f"alterparam a={a}", f"alterparam rpad={rpad}", f"alterparam rsw={rsw}",
                  f"alterparam rl={rl}", f"alterparam rdil={rdil}", "reset", "ac dec 48 2 24k"]
        vecs = []
        for n in AC_VECS.split():
            lines.append(f"let m_{n} = mag(v({n}))")
            lines.append(f"let p_{n} = cph(v({n}))*180/pi")
            vecs += [f"m_{n}", f"p_{n}"]
        lines.append("let zin = mag(v(tip))/mag(i(vzin))")
        lines.append(f"wrdata {name}.txt {' '.join(vecs)} zin")
    return "\n".join(lines)


# --- noise: four configurations, each: gain at 1 kHz (printed) + output noise spectrum (wrdata)
NOISE_RUNS = [  # name, rsrc, a, rsw, rl, output node
    ("A4", "1m", 1, "1g", 300, "line"),     # input shorted, Gain max -> line out (EIN)
    ("A5", "10k", 1, "1g", 300, "line"),    # 10 kohm source, Gain max (EIN)
    ("A12", "1m", 0, "1g", 300, "line"),    # input shorted, Gain 0 -> line out
    ("A17", "1m", 0, "1m", 32, "hp"),       # input shorted, Gain 0, LOW, 32 ohm -> headphone jack
]


def noise_control() -> str:
    lines = ["set wr_singlescale", "set wr_vecnames", "option numdgt=7"]
    for k, (name, rsrc, a, rsw, rl, node) in enumerate(NOISE_RUNS, start=1):
        lines += [f"alterparam rsrc={rsrc}", f"alterparam a={a}", f"alterparam rsw={rsw}",
                  f"alterparam rl={rl}", "reset", "ac lin 1 1k 1k",
                  f"let gain_{name.lower()} = mag(v({node}))", f"print gain_{name.lower()}",
                  f"noise v({node}) vgen dec 40 10 24k",
                  f"setplot noise{2 * k - 1}", f"wrdata noise_{name}.txt onoise_spectrum",
                  f"setplot noise{2 * k}", f"let ntot_{name.lower()} = onoise_total", f"print ntot_{name.lower()}"]
    return "\n".join(lines)


def tran_control(f0: float) -> str:
    """8 periods analysed, 4096 points (as the decks in sim/ do)."""
    if f0 >= 500:
        tran = "tran 1.953125u 9.998046875m 2m 1.953125u"
    else:
        tran = "tran 62.5u 1.2559375 1.0 62.5u"
    return "\n".join(["set wr_singlescale", "option numdgt=7", tran, "linearize v(line) v(bass)",
                      "wrdata wave.txt v(line) v(bass)"])


# ------------------------------------------------------------------------------------------ headphone power
HP = """\
* bass-(inter)face prototype v1 - sim/validation headphone power deck (from sim/headphone_amp.cir; generated)
.include @MODELS@
.param amp=[[amp]] f0=[[f0]] rl=[[rl]] rswl=[[rsw]]
Vrp rawp 0 [[vrawp]]
Vrn rawn 0 [[vrawn]]
Rlump_R415_R418 rawp vhpp {R:lump.R415_R418:100}
Rlump_R419_R422 rawn vhpn {R:lump.R419_R422:100}
C407 vhpp 0 {CE:C407:470u}
C409 0 vhpn {CE:C409:470u}
C408 vhpp 0 {C:C408:100n}
C410 0 vhpn {C:C410:100n}
Vin vol 0 dc 0 sin(0 {amp} {f0})
* left channel
R305 vol hpgl {R:R305:6.8k}
R306 hpgl hpgcl {R:R306:2.2k}
C305 hpgcl hpswl {CX:C305:100u}
R307 hpswl 0 {R:R307:1meg}
Rswl hpswl 0 {rswl}
C401 hpgl 0 {C:C401:100p}
XU401A hpgl nl oll vhpp vhpn NJM4556 iq=[[iq]] vos=[[vosl]]
R401 oll fl {R:R401:6.8k}
R402 fl nl {R:R402:1.8k}
R403 nl 0 {R:R403:33k}
C402 oll nl {C:C402:22p}
R404 oll hpl {R:R404:10}
R405 oll hpl {R:R405:10}
Rload_l hpl 0 {rl}
Cll hpl 0 [[cout]]
* right channel
R308 vol hpgr {R:R308:6.8k}
R309 hpgr hpgcr {R:R309:2.2k}
C306 hpgcr hpswr {CX:C306:100u}
R310 hpswr 0 {R:R310:1meg}
Rswr hpswr 0 {rswl}
C404 hpgr 0 {C:C404:100p}
XU401B hpgr nr orr vhpp vhpn NJM4556 iq=[[iq]] vos=[[vosr]]
R408 orr fr {R:R408:6.8k}
R409 fr nr {R:R409:1.8k}
R410 nr 0 {R:R410:33k}
C405 orr nr {C:C405:22p}
R411 orr hpr {R:R411:10}
R412 orr hpr {R:R412:10}
Rload_r hpr 0 {rl}
Clr hpr 0 [[cout]]
.control
set wr_singlescale
option numdgt=7
[[tran]]
linearize v(hpl) v(vol)
wrdata wave.txt v(hpl) v(vol)
.endc
.end
"""


def hp_deck(u: Unit, setup: Setup, amp: float, f0: float, rl: float, low: bool) -> str:
    from .core import render
    r = rails(u)
    iq = u.uniform("U401.iq", 4.5e-3, 6.0e-3, 4.5e-3)        # per amplifier: 9 / 12 mA per package (typ / max)
    tran = ("tran 62.5u 0.7559375 0.5 62.5u" if f0 < 500 else
            "tran 1.953125u 0.257998046875 0.25 1.953125u")
    return render(HP, u, amp=amp, f0=f0, rl=rl, rsw="1m" if low else "1g", vrawp=r["vrawp"],
                  vrawn=r["vrawn"], iq=iq, vosl=fmt(u.gauss("U401A.vos", 0.5e-3, 6e-3)),
                  vosr=fmt(u.gauss("U401B.vos", 0.5e-3, 6e-3)), cout=setup.out_cable_pf * 1e-12, tran=tran)


# ------------------------------------------------------------------------------------------ DC offset
DC = """\
* bass-(inter)face prototype v1 - sim/validation DC offset deck (from sim/dc_offset.cir; generated)
* Mix at BASS, Volume fully up (test plan section 5 preamble); offsets drawn per unit.
.include @MODELS@
.param rswl=1g
Vp vp 0 [[vp]]
Vn vn 0 [[vn]]
Vhp vhp 0 [[vhp]]
Vhn vhn 0 [[vhn]]
* Rbias_lump = R103 + R104 + R105 (3 x 1 Mohm) || R101 (10 Mohm); Cgain_lump = C108 + C109;
* Rlump_R404_R405 = the two 10 ohm output resistors in parallel
Rbias_lump hiz 0 2.31meg
XU101A hiz buf buf vp vn OPAMP vos=[[v1]]
R106 buf pad {R:R106:680}
XU101B pad inv bass vp vn OPAMP vos=[[v2]]
Rgain_rv101 inv bass {POT:RV101:100k}
R108 inv bass {R:R108:220k}
R109 inv gc {R:R109:680}
Cgain_lump gc 0 200u
Vdac dac 0 [[vdac]]
R614 dac dacl {R:R614:47}
Rmix_end bass mixw 20
Rmix_l mixw dacl {POT:RV301A:100k}
R301 mixw 0 {R:R301:1meg}
XU301A mixw mixl mixl vp vn OPAMP vos=[[v3]]
Rvol_end mixl volw 20
Rvol_l volw 0 {POT:RV302A:50k}
R303 volw 0 {R:R303:1meg}
XU301C volw vol vol vp vn OPAMP vos=[[v4]]
R501 vol line {R:R501:680}
Rref line 0 [[rref]]
R305 vol hpg {R:R305:6.8k}
R306 hpg hpgc {R:R306:2.2k}
C305 hpgc hpsw 100u
R307 hpsw 0 {R:R307:1meg}
Rsw hpsw 0 {rswl}
Ibp 0 hpg [[ibp]]
Ibn 0 nl [[ibn]]
XU401A hpg nl ol vhp vhn NJM4556 vos=[[v5]] ib=0
R401 ol fl {R:R401:6.8k}
R402 fl nl {R:R402:1.8k}
R403 nl 0 {R:R403:33k}
Rlump_R404_R405 ol hp 5
Rload_hp hp 0 32
.control
op
let hp_high_mv = v(hp)*1000
let line_mv = v(line)*1000
print hp_high_mv line_mv
alterparam rswl=1m
reset
op
let hp_low_mv = v(hp)*1000
print hp_low_mv
.endc
.end
"""


def dc_deck(u: Unit, setup: Setup) -> str:
    """DC operating point of the monitor path with the offsets of one unit (bias string 3 x 1 Mohm || 10 Mohm)."""
    from .core import render
    r = rails(u)
    ib = u.uniform("U401.ib", 30e-9, 100e-9, 50e-9)
    iio = u.gauss("U401.iio", 5e-9, 60e-9)
    v1 = u.gauss("U101A.vos", 0.5e-3, 2e-3)
    v2 = u.gauss("U101B.vos", 0.5e-3, 2e-3)
    v3 = u.gauss("U301A.vos", 0.5e-3, 2e-3)
    v4 = u.gauss("U301C.vos", 0.5e-3, 2e-3)
    v5 = u.gauss("U401A.vos", 0.5e-3, 6e-3)
    vdac = u.uniform("U603.vos", -5e-3, 5e-3, 0.0)           # PCM5102A offset not specified (assumption A56)
    return render(DC, u,
                  vp=r["vp"], vn=r["vn"], vhp=r["vhp"], vhn=r["vhn"], v1=fmt(v1), v2=fmt(v2), v3=fmt(v3),
                  v4=fmt(v4), v5=fmt(v5), vdac=fmt(vdac), ibp=fmt(ib + iio / 2), ibn=fmt(ib - iio / 2),
                  rref=setup.rin_ref)


# ------------------------------------------------------------------------------------------ power sequence (pops)
POP = """\
* bass-(inter)face prototype v1 - sim/validation power-up / plug pop deck (from sim/power_sequence.cir; generated)
* Run 1: USB plug-in at 10 ms, headphone plug in at 1.5 s / out at 2.0 s, USB pulled at 3.0 s.  Run 2: slow sag of
* +5V (thresholds).  The 1 V "pop" sources behind the output resistors are the stand-in of sim/power_sequence.cir.
.include @MODELS@
.param mode=0
V0 n0 0 pwl(0 0 10m 0 16m 5 3.0 5 3.00042 0 6 0)
V1 n1 0 pwl(0 0 10m 0 16m 5 2.0 5 3.0 3.6 4.0 5 6 5)
Bv5 v5 0 V = (1-{mode})*v(n0) + {mode}*v(n1)
Vplug plug 0 pwl(0 0 1.5 0 1.5001 1 2.0 1 2.0001 0)
Shp hpsn 0 plug 0 SWOPEN
.model SWOPEN SW(VT=0.5 VH=0.1 RON=1g ROFF=0.05)
Bon bon 0 V = v(v5) > 2.45 ? 1 : 0
Ron bon bond 3k
Con bond 0 10u
Btp tp 0 V = max(v(v5)-0.4, 0) + v(bond)*([[vrawp]] - max(v(v5)-0.4, 0))
Rtp tp tpd 0.3
Dtp tpd vrawp DSCH
Crp vrawp 0 30u
Btn tn 0 V = [[vrawn]]*v(bond)
Rtn tn tnd 1
Dtn vrawn tnd DSCH
Crn 0 vrawn 20u
Rdn vrawn 0 20k
R711 vrawp cmbp {R:R711:220}
C722 cmbp 0 {CE:C722:470u}
Q702 vrawp cmbp vp MMBT3904
Cdec_8v2 vp 0 20u
Rload_8v2 vp 0 330
R712 vrawn cmbn {R:R712:220}
C725 0 cmbn {CE:C725:470u}
Q703 vrawn cmbn vn SS8550
Cdec_7v8 0 vn 20u
Rload_7v8 vn 0 390
R713 vrawp v5ain {R:R713:33}
C728 v5ain 0 10u
Rload_5va v5ain 0 320
Rlump_R415_R418 vrawp vhpp {R:lump.R415_R418:100}
C407 vhpp 0 {CE:C407:470u}
Rlump_R419_R422 vrawn vhpn {R:lump.R419_R422:100}
C409 0 vhpn {CE:C409:470u}
Rload_hpamp vhpp vhpn 1.8k
D705 vrawp vhold D1N4148
R714 vhold vholdc {R:R714:1k}
C731 vholdc 0 {CE:C731:470u}
C732 vhold 0 100n
R801 v5 vref {R:R801:1.2k}
XU801 vref 0 vref REF431 vref=[[vref431]]
R802 v5 vbdiv {R:R802:33k}
R803 vbdiv 0 {R:R803:56k}
C801 vbdiv 0 {C:C801:10n}
R804 vbdiv pbn {R:R804:470k}
R805 v5 pbn {R:R805:100k}
R806 v5 dlya {R:R806:1meg}
R807 dlya dly {R:R807:470k}
C802 dly 0 {C:C802:1u}
R808 dly dlyd {R:R808:100}
D801 dlyd pbn D1N4148
XU802A vbdiv vref pbn 0 v5 COMPS vos=[[vosa]]
XU802B vref dly runn 0 v5 COMPS vos=[[vosb]]
XU803A vref ldly runln 0 v5 COMPS vos=[[vosc]]
XU803B dly vref muten 0 v5 COMPS vos=[[vosd]]
R809 v5 muten {R:R809:100k}
D803 ldly muten D1N4148
R810 v5 ldly {R:R810:1meg}
C805 ldly 0 {C:C805:100n}
R811 v5 hpsn {R:R811:100k}
C806 hpsn 0 {C:C806:100n}
R812 hpsn hpsb {R:R812:100k}
R813 ldly ldlyq {R:R813:1k}
Q801 ldlyq hpsb 0 MMBT3904
Q802 mutehp mhb vhold SS8550
R814 mhb 0 {R:R814:220k}
R815 mutehp vn {R:R815:1meg}
Q803 mhb mhi vhold SS8550
R816 vhold mhi {R:R816:1meg}
R817 mhi runn {R:R817:220k}
Q804 muteln mlb vhold SS8550
R818 mlb 0 {R:R818:220k}
R819 muteln vn {R:R819:1meg}
Q805 mlb mli vhold SS8550
R820 vhold mli {R:R820:1meg}
R821 mli runln {R:R821:220k}
Bpop pop 0 V = min(1, max(min(v(vhpp), -v(vhpn)) - 1.0, 0))
Rlump_R404_R405 pop hp 5
MQ401 hp gh sh AO3400A
MQ402 0 gh sh AO3400A
R406 gh sh {R:R406:1meg}
C403 gh sh {C:C403:10n}
R407 sh vn {R:R407:100k}
D401 mutehp gh D1N4148
Rload_hp hp 0 32
Bpopl popl 0 V = min(1, max(min(v(vp), -v(vn)) - 0.8, 0))
R501 popl ln {R:R501:680}
MQ501 ln gl sl AO3400A
MQ502 0 gl sl AO3400A
R502 gl sl {R:R502:1meg}
C501 gl sl {C:C501:10n}
R503 sl vn {R:R503:100k}
D501 muteln gl D1N4148
Rref ln 0 [[rref]]
.control
set wr_singlescale
option numdgt=7
tran 100u 5 0 100u
let vgsh = v(gh) - v(sh)
let vgsl = v(gl) - v(sl)
let hpmv = abs(v(hp))*1000
let lnmv = abs(v(ln))*1000
meas tran pop_up_mv max hpmv from=0 to=0.9
meas tran pop_line_up_mv max lnmv from=0 to=0.9
meas tran pop_line_muted_mv max lnmv from=0.05 to=0.9
meas tran tun when vgsh=1.0 fall=1
let t_unmute_s = tun - 0.016
print t_unmute_s
meas tran tlm when vgsl=3.0 rise=2
let t_line_mute_ms = (tlm - 1.5)*1000
meas tran tlu when vgsl=1.0 fall=2
let t_line_unmute_ms = (tlu - 2.0)*1000
print t_line_mute_ms t_line_unmute_ms
meas tran t389 when v(v5)=3.89 fall=1
meas tran tmute when vgsh=3.0 rise=2
let t_mute_ms = (tmute - t389)*1000
print t_mute_ms
meas tran pop_down_mv max hpmv from=3.001 to=5
meas tran pop_line_down_mv max lnmv from=3.001 to=5
[[wave]]
alterparam mode=1
reset
tran 100u 4.2 0 100u
meas tran vth_fall_v find v(v5) when v(pbn)=2.0 fall=1
meas tran vth_rise_v find v(v5) when v(pbn)=2.0 rise=2
.endc
.end
"""


def pop_deck(u: Unit, setup: Setup, waveform: bool) -> str:
    from .core import render
    r = rails(u)
    wave = "wrdata pop.txt v(hp) v(ln) v(v5) v(vp) vgsh vgsl" if waveform else ""
    vref = u.uniform("U801.vref", 2.495 * 0.99, 2.495 * 1.01, 2.495)      # CJ431, 1 % grade (04 section 7)
    vos = {k: fmt(u.gauss(f"{ref}.vos", 2e-3, 5e-3))
           for ref, k in (("U802A", "vosa"), ("U802B", "vosb"), ("U803A", "vosc"), ("U803B", "vosd"))}
    return render(POP, u, vrawp=r["vrawp"] - 0.017, vrawn=r["vrawn"], vref431=vref, rref=setup.rin_ref,
                  wave=wave, **vos)


# ------------------------------------------------------------------------------------------ supply current
SUPPLY = """\
* bass-(inter)face prototype v1 - sim/validation supply-current deck (from sim/startup.cir; generated)
* Connector source -> VBUS path resistance -> +5V node.  Behavioural boost converter (output-voltage soft start of
* startup.cir) whose input current = output power / efficiency / v(+5V) is drawn from the +5V node.  Real capacitance
* multipliers, 78L05 branch, hold-up, headphone supply networks and both NJM4556A channels with their loads; the
* other quiescent currents are current sinks (values per unit: typical ... data-sheet maximum).
.include @MODELS@
.param amp=[[amp]] f0=31.25 rl=[[rl]] rswl=[[rsw]]
Vconn conn 0 pwl(0 0 0.11 0 0.20 [[vconn]] 10 [[vconn]])
Rpath conn v5 [[rpath]]
C5 v5 0 40u
Bon bon 0 V = v(v5) > 2.4 ? 1 : 0
Ron bon bond 10k
Con bond 0 1u
Bcs cs 0 V = 7.81*[[kb]]*v(bond)
* model.R_ss = 2 x R710 (82 kohm): the time constant 2 x 82k x 470n of startup.cir's soft-start model
Rss_model cs vc {R:model.R_ss:164k}
C715 vc 0 {C:C715:470n}
Bvb vbs 0 V = max(v(v5)-0.4, v(bond)*(5.143*[[kb]] + v(vc)/2))
Vsp vbs vbs2 0
Rvb vbs2 vboost 0.05
Cdec_vboost vboost 0 20u
Rbead_p vboost vrawp 0.2
Cdec_vrawp vrawp 0 20u
Bvn vns 0 V = -v(bond)*(5.143*[[kb]] + v(vc)/2 - 0.447)
Vsn vns2 vns 0
Rvn vns2 vrawn 2
Cdec_vrawn 0 vrawn 20u
Rdn vrawn 0 100k
Bconv v5 0 I = v(bond)*(v(vbs)*i(Vsp) - v(vns)*i(Vsn))/[[eff]]/max(v(v5),1) + (1-v(bond))*i(Vsp)
* filtered rails
R711 vrawp cmbp {R:R711:220}
C722 cmbp 0 {CE:C722:470u}
Q702 vrawp cmbp vp MMBT3904
Cdec_8v2 vp 0 20u
Bip vp 0 I = [[ip]]*min(max(v(vp)/2,0),1)
R712 vrawn cmbn {R:R712:220}
C725 0 cmbn {CE:C725:470u}
Q703 vrawn cmbn vn SS8550
Cdec_7v8 0 vn 20u
Bin 0 vn I = [[in]]*min(max(-v(vn)/2,0),1)
R713 vrawp v5ain {R:R713:33}
C728 v5ain 0 10u
B5a v5ain 0 I = [[i5a]]*min(max(v(v5ain)/5,0),1)
D705 vrawp vhold D1N4148
R714 vhold vholdc {R:R714:1k}
C731 vholdc 0 {CE:C731:470u}
* headphone amplifier with its supply networks, both channels, signal from 1.4 s
* (lump.R401_R402 = R401 + R402 = 8.6 kohm, Rlump_R404_R405 = R404 || R405 = 5 ohm; right channel likewise)
Rlump_R415_R418 vrawp vhpp {R:lump.R415_R418:100}
C407 vhpp 0 {CE:C407:470u}
Rlump_R419_R422 vrawn vhpn {R:lump.R419_R422:100}
C409 0 vhpn {CE:C409:470u}
Vin vol 0 dc 0 sin(0 {amp} {f0} 1.4)
R305 vol hpgl {R:R305:6.8k}
R306 hpgl hpgcl {R:R306:2.2k}
C305 hpgcl hpswl {CX:C305:100u}
R307 hpswl 0 1meg
Rswl hpswl 0 {rswl}
XU401A hpgl nl oll vhpp vhpn NJM4556 iq=[[iq]]
Rlump_R401_R402 oll nl {R:lump.R401_R402:8.6k}
R403 nl 0 {R:R403:33k}
C402 oll nl 22p
C401 hpgl 0 100p
Rlump_R404_R405 oll hpl 5
Rload_l hpl 0 {rl}
Cll hpl 0 300p
R308 vol hpgr {R:R308:6.8k}
R309 hpgr hpgcr {R:R309:2.2k}
C306 hpgcr hpswr {CX:C306:100u}
R310 hpswr 0 1meg
Rswr hpswr 0 {rswl}
XU401B hpgr nr orr vhpp vhpn NJM4556 iq=[[iq]]
Rlump_R408_R409 orr nr {R:lump.R408_R409:8.6k}
R410 nr 0 {R:R410:33k}
C405 orr nr 22p
C404 hpgr 0 100p
Rlump_R411_R412 orr hpr 5
Rload_r hpr 0 {rl}
Clr hpr 0 300p
* loads straight from +5V (3.3 V regulators, LM393, LEDs, reference)
B5l v5 0 I = [[i5]]*min(max((v(v5)-2.5)/1.0, 0), 1)
.control
set wr_singlescale
option numdgt=7
tran 100u 2.52 0 100u
let iin = -i(vconn)*1000
meas tran iin_peak_ma max iin from=0 to=1.39
meas tran iin_avg_ma avg iin from=2.0 to=2.512
meas tran v5_node_v avg v(v5) from=2.0 to=2.512
meas tran vpos_final_v find v(vp) at=1.39
meas tran vneg_final_v find v(vn) at=1.39
let xp = v(vp)/vpos_final_v
let xn = v(vn)/vneg_final_v
meas tran tp when xp=0.98 rise=1
meas tran tn when xn=0.98 rise=1
let t_rails_s = max(tp, tn)
print t_rails_s
[[wave]]
.endc
.end
"""

SUPPLY_CASES = [  # case id, connector V, VOL amplitude (V peak), load, LOW?
    ("idle-5v0", 5.0, 0.0, 32, False),
    ("idle-4v5", 4.5, 0.0, 32, False),
    ("low32-fs-4v5", 4.5, 2.970, 32, True),
    ("high150-fs-4v5", 4.5, 2.970, 150, False),
    ("high300-clip-4v5", 4.5, 6.0, 300, False),
    ("high150-clip-4v5", 4.5, 6.0, 150, False),
]

# quiescent loads (mA): (typ, max), docs/04_schematic_notes.md section 9.5 / support/power_budget.py
LOADS_P = {"opa1679": (16.0, 20.0), "tl072": (2.8, 5.0), "mute_hold": (0.5, 1.0)}
LOADS_N = {"opa1679": (16.0, 20.0), "tl072": (2.8, 5.0), "mute_hold": (0.5, 1.0), "src_bias": (0.3, 0.3)}
LOADS_5A = {"78l05_iq": (3.0, 6.0), "pcm1808_vcc": (17.2, 22.0), "ladder": (0.7, 0.8)}
LOADS_5V = {"rp2040": (25.0, 40.0), "flash": (1.0, 5.0), "pcm5102a": (25.0, 32.0), "pcm1808_vdd": (12.0, 16.0),
            "lm393": (2.5, 5.0), "leds": (5.0, 9.0), "ref_div": (2.5, 3.0)}
SIGNAL_MA = 2.6


def _load_sum(u: Unit, prefix: str, table: dict) -> float:
    """Each group drawn uniformly between 2/3 of typical (04 section 9.5: 'quiescent currents at two thirds')
    and the data-sheet maximum; nominal = typical."""
    tot = 0.0
    for k, (typ, mx) in table.items():
        tot += u.uniform(f"load.{prefix}.{k}", 2.0 / 3.0 * typ, mx, typ)
    return tot


def supply_deck(u: Unit, case: tuple, waveform: bool = False) -> str:
    from .core import render
    _, vconn, amp, rl, low = case
    r = rails(u)
    ip = (_load_sum(u, "p", LOADS_P) + SIGNAL_MA) * 1e-3
    in_ = (_load_sum(u, "n", LOADS_N) + SIGNAL_MA) * 1e-3
    i5a = _load_sum(u, "5a", LOADS_5A) * 1e-3
    i5 = _load_sum(u, "5v", LOADS_5V) * 1e-3
    iq = u.uniform("U401.iq", 4.5e-3, 6.0e-3, 4.5e-3)
    eff = u.uniform("U704.eff", 0.78, 0.86, 0.82)
    rpath = u.uniform("vbus.rpath", 0.15, 0.26, 0.175)
    wave = "linearize iin v(vp) v(vn)\nwrdata supply.txt iin v(vp) v(vn)" if waveform else ""
    return render(SUPPLY, u, amp=amp, rl=rl, rsw="1m" if low else "1g", vconn=vconn, rpath=rpath,
                  kb=r["kb"], eff=eff, ip=ip, **{"in": in_}, i5a=i5a, i5=i5, iq=iq, wave=wave)

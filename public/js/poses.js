// poses.js: the shapes the trainer moves through. Numbers left out keep their standing value (see STAND in figure.js).
export const P = {
  stand: {},
  // ---- deep breathing: hands low at the belly, arms float up and out ----
  breatheOut: { Lup: 15, Rup: 15, Lfwd: 46, Rfwd: 46, Lbend: 58, Rbend: 58, Lel: 8, Rel: 8, Lpalm: -62, Rpalm: -62, curl: 10 },
  breatheIn: { Lup: 60, Rup: 60, Lfwd: 30, Rfwd: 30, Lbend: 26, Rbend: 26, Lpalm: -46, Rpalm: -46, curl: 7, spread: 3, cp: -3, hp: -4 },
  // ---- half moon ----
  armsOut: { Lup: 92, Rup: 92, Lfwd: 4, Rfwd: 4, Lbend: 5, Rbend: 5, curl: 6, Lpalm: -20, Rpalm: -20, Lx: .03, Rx: -.03 },
  overhead: { Lup: 172, Rup: 172, Lfwd: 8, Rfwd: 8, Lbend: 6, Rbend: 6, meet: 1, mx: .0125, my: .300, mz: .012, point: 90, Lx: .03, Rx: -.03, cp: -1 },
  moonL: { Lup: 172, Rup: 172, Lfwd: 8, Rfwd: 8, Lbend: 6, Rbend: 6, meet: 1, mx: .0125, my: .300, mz: .012, point: 90, Lx: .03, Rx: -.03, px: -.040, pside: -5, cside: 28, hside: 4 },
  moonR: { Lup: 172, Rup: 172, Lfwd: 8, Rfwd: 8, Lbend: 6, Rbend: 6, meet: 1, mx: .0125, my: .300, mz: .012, point: 90, Lx: .03, Rx: -.03, px: .040, pside: 5, cside: -28, hside: -4 },
  // ---- warrior two: wide feet, one knee bends, arms level ----
  wide: { Lx: .255, Rx: -.255, Lout: 14, Rout: 14, Lup: 90, Rup: 90, Lfwd: 0, Rfwd: 0, Lbend: 4, Rbend: 4, curl: 5 },
  wideL: { Lx: .27, Rx: -.27, Lout: 86, Rout: 6, Lz: -.012, Rz: .012, Lup: 90, Rup: 90, Lfwd: 0, Rfwd: 0, Lbend: 4, Rbend: 4, curl: 5, hyaw: 68, pyaw: 8 },
  warriorL: { Lx: .27, Rx: -.27, Lout: 88, Rout: 4, Lz: -.012, Rz: .012, px: .102, py: -.105, pyaw: 14, cyaw: -10, Lup: 90, Rup: 90, Lfwd: 0, Rfwd: 0, Lbend: 4, Rbend: 4, curl: 4, hyaw: 72 },
  // ---- tree: the foot rests on the calf, never on the knee ----
  shift: { px: -.052, pside: 0, Lheel: 24, Lout: 26, Lx: .045, Rx: -.045, Rout: 4, Lup: 26, Rup: 26, Lbend: 12, Rbend: 12 },
  treeLow: { px: -.050, Lperch: 1, at: .60, Rx: -.045, Rout: 4, Lx: .045, Lup: 48, Rup: 48, Lbend: 14, Rbend: 14, Lfwd: 12, Rfwd: 12, curl: 8 },
  treePalms: { px: -.050, Lperch: 1, at: .60, Rx: -.045, Rout: 4, Lx: .045, Lup: 38, Rup: 38, Lfwd: 50, Rfwd: 50, Lbend: 105, Rbend: 105, meet: 1, mx: .0125, my: -.112, mz: .128, point: 78 },
  treeHigh: { px: -.050, Lperch: 1, at: .60, Rx: -.045, Rout: 4, Lx: .045, Lup: 172, Rup: 172, Lfwd: 8, Rfwd: 8, Lbend: 14, Rbend: 14, meet: 1, mx: .0125, my: .292, mz: .014, point: 90 },
  palms: { Lup: 38, Rup: 38, Lfwd: 50, Rfwd: 50, Lbend: 105, Rbend: 105, meet: 1, mx: .0125, my: -.112, mz: .128, point: 78 },
  bow: { Lup: 38, Rup: 38, Lfwd: 50, Rfwd: 50, Lbend: 105, Rbend: 105, meet: 1, mx: .0125, my: -.112, mz: .128, point: 78, pp: 9, cp: 12, hp: 13, pz: -.02 }
};
// The same pose for the other side of the body.
export const mirror = p => { const o = {}; for (const [k, v] of Object.entries(p)) { if (/^[LR]/.test(k)) o[(k[0] === 'L' ? 'R' : 'L') + k.slice(1)] = k.slice(1) === 'x' ? -v : v; else o[k] = ['px', 'pyaw', 'pside', 'cyaw', 'cside', 'hyaw', 'hside', 'face'].includes(k) ? -v : v; } return o; };

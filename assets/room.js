import { RoundedBoxGeometry } from "./RoundedBoxGeometry.js"
export async function build(T, canvas, w, h) {
  const r = new T.WebGLRenderer({
    canvas,
    antialias: true,
    powerPreference: "high-performance",
    preserveDrawingBuffer: true,
  })
  r.setSize(w, h, false)
  r.shadowMap.enabled = true
  r.shadowMap.type = T.PCFSoftShadowMap
  const sc = new T.Scene(),
    cam = new T.OrthographicCamera(-4, 4, 8, -8, 0.05, 130)
  sc.background = new T.Color("#ffdfae")
  const pi = Math.PI,
    { cos, sin, abs, max, min } = Math,
    clamp = (x) => max(0, min(1, x)),
    smooth = (x) => ((x = clamp(x)), x * x * (3 - 2 * x)),
    mix = (a, b, t) => a + t * (b - a)
  let seed = 642
  const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647,
    R = (a, b) => a + (b - a) * rand(),
    pick = (a) => a[Math.floor(a.length * rand())]
  const cream = "#fff3ce",
    white = "#fffbed",
    ochre = "#e09442",
    red = "#ed533a",
    wood = "#bd6337",
    nut = "#89462b",
    trim = "#9d5735",
    tea = "#72b89b",
    leaf = "#599058",
    green = "#a6c384",
    mint = "#97d5c8",
    candy = "#fa8a7a",
    dusk = "#533538",
    sugar = "#ffda8f",
    gold = "#f7b932",
    toast = "#d99352",
    terra = "#ce6134",
    ink = "#42313a"
  const sun = new T.DirectionalLight(0xffe0ac, 2.12)
  sun.position.set(3, 10, -6)
  sun.target.position.set(0, 0, 0)
  sun.castShadow = true
  sun.shadow.mapSize.set(2048, 2048)
  sun.shadow.bias = -0.00025
  sun.shadow.normalBias = 0.011
  Object.assign(sun.shadow.camera, { left: -8, right: 8, bottom: -8, top: 8, near: 0.1, far: 30 })
  sun.shadow.camera.updateProjectionMatrix()
  const fill = new T.DirectionalLight(0xffefe0, 0.57)
  fill.position.set(3, 6, 4)
  sc.add(sun, sun.target, fill, new T.HemisphereLight(0xfff4f2, 0xffc4b2, 1.65))
  const mats = new Map(),
    geo = new Map()
  function cached(k, f) {
    if (!geo.has(k)) geo.set(k, f())
    return geo.get(k)
  }
  function mat(c) {
    if (c.isMaterial) return c
    if (!mats.has(c)) mats.set(c, new T.MeshStandardMaterial({ color: c, roughness: 0.74 }))
    return mats.get(c)
  }
  function obj(g, o, x, y, z) {
    o.position.set(x, y, z)
    g.add(o)
    return o
  }
  function G(g, x = 0, y = 0, z = 0) {
    return obj(g, new T.Group(), x, y, z)
  }
  function mesh(g, ge, c, x, y, z, cast = true) {
    let m = new T.Mesh(ge, mat(c))
    m.castShadow = cast
    m.receiveShadow = true
    return obj(g, m, x, y, z)
  }
  function B(g, x, y, z, a, b, d, c, k = 0.014, cast = true) {
    let rad = min(k, a * 0.47, b * 0.47, d * 0.47),
      ge = cached("b" + [a, b, d, rad], () =>
        rad > 0 ? new RoundedBoxGeometry(a, b, d, 2, rad) : new T.BoxGeometry(a, b, d),
      )
    return mesh(g, ge, c, x, y, z, cast)
  }
  function ball(g, x, y, z, a, b, d, c) {
    let m = mesh(
      g,
      cached("s", () => new T.SphereGeometry(1, 20, 13)),
      c,
      x,
      y,
      z,
    )
    m.scale.set(a, b, d)
    return m
  }
  function C(g, x, y, z, a, b, d, c, k = 28) {
    return mesh(
      g,
      cached("c" + [a, b, d, k], () => new T.CylinderGeometry(a, b, d, k)),
      c,
      x,
      y,
      z,
    )
  }
  function ring(g, x, y, z, s, a, c) {
    let m = mesh(
      g,
      cached("t" + [s, a], () => new T.TorusGeometry(s, a, 9, 32)),
      c,
      x,
      y,
      z,
    )
    m.rotation.x = pi / 2
    return m
  }
  function drawtex(fun, dim = 512) {
    let el = document.createElement("canvas")
    el.width = el.height = dim
    fun(el.getContext("2d"), dim)
    let tex = new T.CanvasTexture(el)
    tex.colorSpace = T.SRGBColorSpace
    tex.anisotropy = 6
    return tex
  }
  const soft = drawtex((a, n) => {
    let q = a.createRadialGradient(256, 256, 0, 256, 256, 256)
    q.addColorStop(0, "#49161ff1")
    q.addColorStop(0.45, "#6426269d")
    q.addColorStop(1, "#64262600")
    a.fillStyle = q
    a.fillRect(0, 0, n, n)
  })
  function ao(g, x, y, z, s, t, alpha = 0.48) {
    const m = mesh(
      g,
      cached("sq", () => new T.PlaneGeometry(1, 1)),
      new T.MeshBasicMaterial({ map: soft, transparent: true, opacity: alpha, depthWrite: false }),
      x,
      y + 0.006,
      z,
      false,
    )
    m.scale.set(s, t, 1)
    m.rotation.x = -pi / 2
    return m
  }
  let times = [],
    actions = []
  function drop(t, x, y, z, ang = 0, height = 0.84) {
    let a = G(sc, x, y, z)
    a.rotation.y = ang
    times.push(t + 0.37)
    actions.push([a, t, x, y, z, height])
    return a
  }
  let room = G(sc)
  function pillow(g, x, y, z, a, b, d, c) {
    return B(g, x, y, z, a, b, d, c, 0.23)
  }
  function mug(g, x, y, z, s, c) {
    let a = G(g, x, y, z)
    a.scale.setScalar(s)
    ao(a, 0, 0, 0, 0.53, 0.51)
    C(a, 0, 0.16, 0, 0.192, 0.155, 0.297, c)
    ring(a, 0, 0.309, 0, 0.181, 0.018, c)
    C(a, 0, 0.308, 0, 0.169, 0.169, 0.002, "#97542c")
    ring(a, 0.202, 0.17, 0, 0.082, 0.025, c).rotation.x = 0
  }
  function vase(g, x, y, z, s, c, blossoms = false) {
    let a = G(g, x, y, z)
    a.scale.setScalar(s)
    ao(a, 0, 0, 0, 0.944, 0.787)
    C(a, 0, 0.248, 0, 0.356, 0.248, 0.495, c)
    ring(a, 0, 0.441, 0, 0.35, 0.037, c)
    C(a, 0, 0.5, 0, 0.315, 0.315, 0.022, trim)
    for (let i = 0; i < 14; i++) {
      let u = i * 2.396,
        l = 0.31 + 0.148 * cos(i * 3.4),
        b = R(0.78, 1.52),
        x = cos(u) * l,
        z = sin(u) * l
      let e = ball(
        a,
        x * 0.48,
        0.53 + (b - 0.5) * 0.48,
        z * 0.48,
        0.138,
        0.395,
        0.09,
        pick([leaf, green, "#7ab664", "#4b9248"]),
      )
      e.rotation.order = "YXZ"
      e.rotation.y = -u
      e.rotation.z = -l * 1.33
      if (blossoms && i % 2 == 0) {
        let f = G(a, x, b - 0.027, z)
        f.rotation.y = -u + pi / 2
        for (let j = 0; j < 6; j++)
          ball(
            f,
            0.109 * cos((pi * j) / 3),
            0.109 * sin((pi * j) / 3),
            0,
            0.084,
            0.087,
            0.05,
            i % 3 ? white : gold,
          )
        ball(f, 0, 0, 0.052, 0.073, 0.073, 0.074, i % 3 ? gold : terra)
      }
    }
  }
  function bowl(g, x, y, z, s, c) {
    let a = G(g, x, y, z)
    a.scale.setScalar(s)
    ao(a, 0, 0, 0, 1.04, 0.98)
    C(a, 0, 0.193, 0, 0.391, 0.188, 0.317, c)
    ring(a, 0, 0.333, 0, 0.383, 0.034, c)
    C(a, 0, 0.355, 0, 0.361, 0.36, 0.009, cream)
    ring(a, 0, 0.159, 0, 0.282, 0.021, terra)
    return a
  }
  function bun(g, x, y, z, s) {
    let a = G(g, x, y, z)
    a.scale.setScalar(s)
    ball(a, 0, 0.085, 0, 0.176, 0.101, 0.107, "#f7d59e")
    for (let j = 0; j < 7; j++) {
      let u = (j - 3) * 0.045
      ball(a, u, 0.141 - 3.42 * u * u, 0.021 * sin(j * 4.5), 0.044, 0.072, 0.06, cream).rotation.z =
        -u * 2.16
    }
  }
  function basket(g, x, y, z, s) {
    let a = G(g, x, y, z)
    a.scale.setScalar(s)
    ao(a, 0, 0, 0, 1.84, 1.84)
    C(a, 0, 0.233, 0, 0.758, 0.746, 0.432, toast)
    ring(a, 0, 0.04, 0, 0.731, 0.04, nut)
    for (let j = 0; j < 3; j++) ring(a, 0, 0.18 + j * 0.127, 0, 0.75, 0.022, j == 1 ? wood : sugar)
    C(a, 0, 0.467, 0, 0.705, 0.695, 0.038, cream)
    ring(a, 0, 0.462, 0, 0.728, 0.04, ochre)
    for (let j = 0; j < 7; j++) {
      let a1 = (j * 2 * pi) / 7
      bun(a, 0.464 * cos(a1), 0.49, 0.458 * sin(a1), 1.13)
    }
    bun(a, -0.12, 0.5, 0, 1)
    bun(a, 0.134, 0.5, 0.029, 1)
  }
  let world = G(sc)
  const grad = drawtex((p, n) => {
    let g = p.createLinearGradient(0, 0, 0, n)
    g.addColorStop(0, "#fff4c8")
    g.addColorStop(0.45, "#ffe6a7")
    g.addColorStop(1, "#ffc696")
    p.fillStyle = g
    p.fillRect(0, 0, n, n)
  })
  sc.background = grad
  ao(sc, 0.462, -0.785, 0.893, 16.72, 14.58, 0.493)
  B(world, 0, -0.306, 0, 9.84, 0.533, 8.58, nut, 0.095)
  for (let i = 0; i < 20; i++) {
    let z = -3.99 + i * 0.42,
      start = -4.81
    while (start < 4.79) {
      let end = min(4.81, start + R(1.95, 3.82))
      let t = pick(["#d58a52", "#df975e", "#d78c58", "#e39d67", "#e9a161", "#e59c69"])
      B(world, (start + end) / 2, -0.061, z, end - start - 0.012, 0.118, 0.414, t, 0.012)
      start = end
    }
  }
  const paper = drawtex((p, W) => {
    p.fillStyle = "#ffe3b8"
    p.fillRect(0, 0, W, W)
    for (let i = 0; i < 8; i++) {
      p.fillStyle = "#ffd79f"
      p.fillRect(i * 64, 0, 14, 512)
    }
    for (let i = 0; i < 4; i++)
      for (let j = 0; j < 4; j++) {
        let x = i * 128 + 35,
          y = j * 128 + 44 + (i % 2) * 62
        for (let k = 0; k < 5; k++) {
          p.fillStyle = "#fff6d6"
          p.beginPath()
          p.arc(x + 10 * cos(k * 1.257), y + 10 * sin(k * 1.257), 6, 0, 2 * pi)
          p.fill()
        }
        p.fillStyle = "#f7a054"
        p.beginPath()
        p.arc(x, y, 6, 0, 2 * pi)
        p.fill()
      }
  })
  paper.wrapS = paper.wrapT = T.RepeatWrapping
  paper.repeat.set(4.25, 4)
  const walls = new T.MeshLambertMaterial({ map: paper })
  B(world, -4.93, 4.59, 0, 0.235, 9.22, 8.57, walls, 0, false)
  B(world, 0, 4.59, -4.319, 9.91, 9.22, 0.23, walls, 0, false)
  for (let side of [0, 1]) {
    let g = side ? G(world, -4.784, 0, 0) : G(world, 0, 0, -4.176)
    g.rotation.y = (side * pi) / 2
    let n = side ? 8.44 : 9.64
    B(g, 0, 1.086, 0, n, 2.172, 0.055, "#cd8362")
    for (let j = 0; j < (side ? 21 : 24); j++)
      for (let i = 0; i < 6; i++)
        B(
          g,
          -n / 2 + 0.2 + j * 0.402,
          0.19 + i * 0.357,
          0.038,
          0.395,
          0.35,
          0.081,
          pick(["#ffedcc", "#fff0d4", "#fff6d6", "#fbe2b2"]),
          0.022,
        )
    for (let y of [0.088, 2.217]) B(g, 0, y, 0.095, n, 0.151, 0.167, y < 1 ? wood : toast)
    for (let y of [5.53, 5.758])
      B(g, 0, y, 0.035, n, 0.186, 0.156, y < 5.6 ? toast : wood, 0.022, false)
  }
  let win = G(world, -1.625, 2.993, -4.01)
  const view = drawtex((p, n) => {
    let a = p.createLinearGradient(0, 0, 0, 512)
    a.addColorStop(0, "#67cde9")
    a.addColorStop(0.66, "#fffcd4")
    a.addColorStop(1, "#ffd697")
    p.fillStyle = a
    p.fillRect(0, 0, n, n)
    function orb(x, y, b, c) {
      p.fillStyle = c
      p.beginPath()
      p.arc(x, y, b, 0, 2 * pi)
      p.fill()
    }
    orb(329, 93, 50, "#fffcc6")
    for (let i = 0; i < 19; i++)
      orb(
        (i % 6) * 21 + (i < 6 ? 70 : i < 12 ? 238 : 405),
        i < 6 ? 116 : i < 12 ? 205 : 142,
        R(15, 34),
        "#fffdf5",
      )
    for (let i = 0; i < 55; i++) orb(R(0, 532), R(351, 422), R(72, 102), "#aec682")
    for (let i = 0; i < 24; i++) {
      let x = R(-42, 520),
        y = R(396, 460)
      orb(x, y, 68, "#789c4a")
      for (let j = 0; j < 50; j++)
        orb(x + R(-38, 38), y + R(-56, 39), R(5, 16), pick(["#9ebc53", "#cbd969", "#ffdf74"]))
    }
    for (let i = 0; i < 138; i++)
      orb(R(0, 530), R(425, 528), R(9, 22), pick(["#ffcb73", "#ff9c68", "#ffc1a1"]))
  })
  B(win, 0, 0, 0, 3.99, 2.87, 0.192, wood, 0.04, false)
  B(win, 0, 0, 0.108, 3.77, 2.661, 0.044, new T.MeshBasicMaterial({ map: view }), 0, false)
  for (let i of [-1, 0, 1]) B(win, i * 1.81, 0, 0.168, 0.121, 2.65, 0.116, cream)
  for (let i of [-1, 0, 1]) B(win, 0, i * 1.283, 0.173, 3.73, 0.11, 0.135, cream)
  B(win, 0, -1.405, 0.133, 4.24, 0.147, 0.61, toast, 0.036)
  for (let i of [-1, 1])
    for (let j = 0; j < 5; j++) {
      let a = B(
        win,
        i * (1.479 + j * 0.127),
        0.062,
        0.268 + cos(j * 3.14) * 0.062,
        0.189,
        2.79,
        0.191,
        j % 2 ? "#f79665" : "#ffbc78",
        0.087,
      )
      a.rotation.z = -i * 0.045
      for (let n = 0; n < 3; n++)
        B(
          win,
          i * (1.479 + j * 0.127),
          -0.612 + 0.081 * n,
          0.369 + cos(j * 3.14) * 0.062,
          0.18,
          0.058,
          0.055,
          n == 1 ? sugar : cream,
        )
    }
  for (let i = 0; i < 18; i++)
    B(
      win,
      -1.92 + i * 0.226,
      1.257,
      0.346,
      0.286,
      0.437,
      0.238,
      i % 2 ? "#e9693c" : "#ff9565",
      0.114,
    )
  vase(win, -1.37, -1.34, 0.248, 0.61, cream)
  vase(win, 1.28, -1.34, 0.28, 0.52, terra, true)
  let leg = G(world, -4.625, 0, -0.199)
  leg.rotation.y = pi / 2
  function print(g, x, y, s, col) {
    let f = G(g, x, y, 0)
    B(f, 0, 0, 0, s, s * 1.23, 0.1, nut, 0.052)
    B(f, 0, 0, 0.064, 0.912 * s, s * 1.14, 0.053, cream)
    B(f, 0, 0, 0.098, 0.78 * s, 0.95 * s, 0.011, col == red ? "#fbd57c" : "#b4d9b3")
    ball(f, 0, -0.048 * s, 0.117, 0.256 * s, 0.237 * s, 0.018, col)
    ball(f, 0.11 * s, 0.217 * s, 0.125, 0.13 * s, 0.063 * s, 0.016, leaf).rotation.z = 0.53
    ball(f, -0.111 * s, 0.044 * s, 0.143, 0.035, 0.07, 0.021, cream).rotation.z = -0.553
  }
  print(leg, 0.725, 3.141, 1.12, red)
  print(leg, -0.415, 3.941, 0.911, "#ffaf2f")
  let clock = G(world, 2.21, 4.75, -3.937)
  ball(clock, 0, 0, 0, 0.649, 0.65, 0.095, nut)
  ball(clock, 0, 0, 0.058, 0.565, 0.565, 0.089, cream)
  for (let i = 0; i < 12; i++)
    ball(
      clock,
      0.47 * sin((i * pi) / 6),
      0.47 * cos((i * pi) / 6),
      0.142,
      0.029,
      0.029,
      0.019,
      trim,
    )
  B(clock, -0.104, 0.045, 0.16, 0.286, 0.035, 0.042, dusk).rotation.z = -0.41
  B(clock, 0.106, 0.132, 0.16, 0.037, 0.367, 0.039, dusk).rotation.z = -0.649
  ball(clock, 0, 0, 0.194, 0.055, 0.055, 0.025, red)
  function cabinet(g, len, col) {
    B(g, 0, 0.736, 0, len - 0.027, 1.378, 1.278, trim, 0.045)
    B(g, 0, 1.436, 0, len, 0.133, 1.413, "#f6c081", 0.044)
    B(g, 0, 1.519, 0, len, 0.051, 1.394, cream, 0.022)
    for (let j of [-1, 1]) {
      let x = j * len * 0.247
      B(g, x, 0.782, 0.663, len * 0.48, 1.203, 0.124, col, 0.057)
      B(g, x, 0.774, 0.73, len * 0.382, 0.98, 0.032, col == tea ? mint : "#f9c482", 0.032)
      ball(g, j * 0.15, 1.102, 0.797, 0.064, 0.064, 0.064, nut)
    }
    ao(g, 0, 0, 0.643, len * 1.8, 0.876)
  }
  for (let i = 0; i < 5; i++) {
    let x = -3.724 + i * 1.861
    let d = drop([-0.75, -0.9, 0.05, 0.88, 1.74][i], x, 0, -3.348)
    cabinet(d, 1.861, i == 3 ? toast : tea)
    if (i == 3) {
      B(d, 0, 0.761, 0.805, 1.57, 1.089, 0.103, cream, 0.044)
      B(d, 0, 0.604, 0.869, 1.314, 0.651, 0.096, "#563630", 0.047)
      B(d, 0, 0.907, 0.925, 1.32, 0.062, 0.097, nut)
      for (let j = -2; j <= 2; j++)
        ball(d, j * 0.294, 1.117, 0.885, 0.072, 0.072, 0.044, j == 2 ? red : nut)
      for (let a of [-1, 1])
        for (let q of [-1, 1]) {
          C(d, a * 0.41, 1.555, q * 0.324, 0.297, 0.307, 0.056, ink)
          ring(d, a * 0.41, 1.601, q * 0.324, 0.197, 0.035, nut)
        }
    }
  }
  let sink = G(sc, -1.75, 1.554, -3.314)
  B(sink, 0, 0, 0, 1.55, 0.079, 1.028, mint, 0.079)
  B(sink, 0, 0.001, 0, 1.359, 0.088, 0.812, "#609893", 0.077)
  let spout = mesh(sink, new T.TorusGeometry(0.27, 0.046, 12, 40, pi), ochre, 0, 0.424, -0.373)
  spout.rotation.y = pi / 2
  C(sink, 0, 0.379, -0.102, 0.053, 0.063, 0.132, nut)
  C(sink, 0, 0.236, -0.637, 0.054, 0.067, 0.451, ochre)
  vase(sc, -3.656, 1.558, -3.329, 0.966, red, true)
  let high = drop(2.48, 2.64, 2.743, -3.808)
  B(high, 0, 0, 0, 3.837, 0.155, 0.731, toast, 0.045)
  for (let i of [-1, 1])
    B(high, i * 1.396, -0.192, 0.023, 0.104, 0.478, 0.122, nut).rotation.x = 0.854
  for (let i = 0; i < 3; i++) {
    let d = drop(3.14 + i * 0.298, 1.276 + i * 0.469, 2.842, -3.762)
    C(d, 0, 0.243, 0, 0.188, 0.188, 0.485, [cream, sugar, mint][i])
    C(d, 0, 0.507, 0, 0.214, 0.201, 0.073, wood)
    ball(d, 0, 0.571, 0, 0.064, 0.053, 0.064, nut)
    B(d, 0, 0.262, 0.188, 0.215, 0.148, 0.019, white)
    B(d, 0, 0.275, 0.201, 0.125, 0.024, 0.009, wood)
  }
  let dishes = drop(4.285, 3.033, 2.831, -3.716)
  for (let i = 0; i < 3; i++) bowl(dishes, 0, i * 0.114, 0, 0.905, [red, mint, white][i])
  vase(drop(4.92, 4.03, 2.831, -3.715), 0, 0, 0, 0.845, cream)
  let pot = drop(5.76, 1.738, 1.605, -3.148)
  C(pot, 0, 0.282, 0, 0.518, 0.453, 0.526, red)
  ring(pot, 0, 0.53, 0, 0.498, 0.038, nut)
  for (let j of [-1, 1]) B(pot, j * 0.561, 0.371, 0, 0.308, 0.136, 0.143, dusk, 0.056)
  ball(pot, 0, 0.538, 0, 0.545, 0.136, 0.545, "#fa7254")
  C(pot, 0, 0.698, 0, 0.1, 0.087, 0.137, ink)
  let board = drop(6.52, 3.774, 1.547, -3.298, 0.144)
  B(board, 0, 0.055, 0, 1.372, 0.091, 0.928, wood, 0.058)
  B(board, 0, 0.103, 0, 1.31, 0.024, 0.866, toast)
  for (let i = 0; i < 3; i++) {
    let d = drop(7.092 + i * 0.209, 3.418 + 0.337 * i, 1.656, -3.285 + 0.14 * cos(i * 3))
    ball(d, 0, 0.139, 0, 0.192, 0.169, 0.191, i == 2 ? red : gold)
    ball(d, 0.037, 0.309, 0, 0.124, 0.043, 0.063, leaf).rotation.z = 0.35
  }
  let knifejar = drop(8.02, 0.391, 1.558, -3.651)
  C(knifejar, 0, 0.258, 0, 0.211, 0.18, 0.5, tea)
  ring(knifejar, 0, 0.504, 0, 0.207, 0.027, cream)
  for (let i = -1; i <= 1; i++) {
    let g = G(knifejar, 0, 0.188, 0)
    g.rotation.z = i * 0.206
    C(g, 0, 0.424, 0, 0.036, 0.036, 0.794, wood)
    ball(g, 0, 0.856, 0, 0.087, 0.159, 0.049, toast)
  }
  let toastie = drop(8.683, -0.455, 1.551, -3.008)
  B(toastie, 0, 0.225, 0, 0.756, 0.453, 0.549, sugar, 0.12)
  for (let i of [-1, 1]) {
    B(toastie, 0, 0.452, i * 0.093, 0.593, 0.025, 0.099, nut)
    B(toastie, 0, 0.516, i * 0.093, 0.46, 0.289, 0.08, toast, 0.077)
    B(toastie, 0, 0.519, i * 0.093 + 0.035, 0.398, 0.221, 0.049, cream, 0.04)
  }
  ball(toastie, 0.183, 0.204, 0.275, 0.067, 0.069, 0.042, red)
  let shelf = drop(9.711, -3.968, 0, -1.496, pi / 2)
  cabinet(shelf, 2.077, toast)
  let oven = drop(10.48, -3.817, 1.547, -1.518, pi / 2)
  B(oven, 0, 0.471, 0, 1.74, 0.935, 1.018, "#faab52", 0.143)
  B(oven, -0.163, 0.464, 0.487, 1.169, 0.64, 0.089, cream, 0.036)
  B(oven, -0.169, 0.46, 0.55, 0.941, 0.422, 0.073, dusk, 0.028)
  B(oven, -0.177, 0.622, 0.602, 0.741, 0.055, 0.087, nut)
  for (let i of [-1, 1]) ball(oven, 0.651, 0.457 + i * 0.162, 0.526, 0.092, 0.095, 0.069, white)
  let fridge = drop(11.33, -3.576, 0, 0.934, pi / 2)
  ao(fridge, 0, 0, 0, 3.27, 2.896)
  B(fridge, 0, 1.733, 0, 2.028, 3.386, 1.69, "#45927e", 0.165)
  for (let i = 0; i < 2; i++) {
    let y = i ? 2.819 : 1.105
    B(fridge, 0, y, 0.744, 2.045, i ? 1.264 : 2.034, 0.54, mint, 0.142)
    B(fridge, -0.736, i ? 2.54 : 1.79, 1.06, 0.111, 0.489, 0.132, cream, 0.047)
  }
  let note = drop(12.215, -2.526, 2.706, 0.652, pi / 2, 0.369)
  B(note, 0, 0, 0, 0.574, 0.563, 0.036, white).rotation.z = 0.147
  for (let i = 0; i < 4; i++)
    B(note, -0.016, 0.084 - i * 0.081, 0.024, 0.36 - 0.019 * i, 0.019, 0.023, toast).rotation.z =
      0.147
  ball(note, -0.027, 0.223, 0.042, 0.077, 0.075, 0.042, red)
  let veg = drop(13.03, -3.39, 3.486, 0.751, pi / 2)
  vase(veg, 0.326, 0, 0, 0.803, cream, true)
  bowl(veg, -0.411, 0, 0, 0.976, red)
  for (let j = 0; j < 5; j++)
    ball(
      veg,
      -0.411 + 0.21 * cos(j * 1.256),
      0.39,
      0.21 * sin(j * 1.256),
      0.17,
      0.17,
      0.171,
      j % 2 ? red : gold,
    )
  let rug = drop(13.85, 0.147, 0.016, 0.979, 0, 0.16)
  let rugTex = drawtex((a, n) => {
    a.fillStyle = "#fff3ca"
    a.fillRect(0, 0, 512, 512)
    for (let i = 0; i < 21; i++)
      for (let j = 0; j < 15; j++) {
        a.fillStyle = ["#fff2cf", "#ffc890", "#ffc890", "#f58a5f"][(i % 2) + (j % 2) * 2]
        a.fillRect(i * 25, j * 35, 25, 35)
      }
    a.lineWidth = 6
    a.strokeStyle = "#ce6348"
    a.strokeRect(7, 8, 498, 496)
    a.lineWidth = 3
    a.strokeStyle = "#ffebbc"
    a.strokeRect(14, 17, 484, 478)
  })
  B(rug, 0, 0, 0, 5.874, 0.036, 4.152, new T.MeshStandardMaterial({ map: rugTex }), 0.014)
  for (let a of [-1, 1])
    for (let j = 0; j < 39; j++)
      B(rug, a * 3, 0.004, -1.966 + j * 0.104, 0.179, 0.028, 0.059, cream, 0.011)
  let bench = drop(14.792, -3.978, 0.023, 2.978)
  ao(bench, 0, 0, 0, 1.95, 2.1)
  C(bench, 0, 0.541, 0, 0.523, 0.342, 1.048, wood)
  ring(bench, 0, 1.049, 0, 0.486, 0.065, nut)
  vase(bench, 0, 1.049, 0, 1.485, candy, true)
  let table = drop(15.742, 0.239, 0.047, 0.714)
  for (let i of [-1, 1])
    for (let j of [-1, 1]) {
      B(table, i * 1.448, 0.697, j * 0.741, 0.196, 1.368, 0.206, wood, 0.06)
      ao(table, i * 1.448, 0.002, j * 0.741, 0.727, 0.73)
    }
  B(table, 0, 1.239, 0, 3.172, 0.197, 1.662, trim, 0.048)
  B(table, 0, 1.427, 0, 3.702, 0.241, 2.072, toast, 0.11)
  B(table, 0, 1.537, 0, 3.681, 0.062, 2.046, "#f2b36a", 0.035)
  ao(table, 0, 0.001, 0, 5.46, 3.39, 0.333)
  function chair(t, x, z, angle, c) {
    let g = drop(t, x, 0.044, z, angle)
    ao(g, 0, 0.003, 0, 1.74, 1.549)
    for (let i of [-1, 1])
      for (let j of [-1, 1])
        B(g, 0.39 * i, 0.427, 0.364 * j, 0.122, 0.803, 0.121, wood).rotation.z = i * 0.081
    B(g, 0, 0.796, 0, 1.163, 0.18, 1.052, toast, 0.079)
    pillow(g, 0, 0.948, 0, 1.096, 0.168, 0.967, c)
    for (let i of [-1, 1])
      B(g, 0.431 * i, 1.386, 0.445, 0.117, 1.224, 0.116, wood).rotation.x = 0.091
    B(g, 0, 1.893, 0.487, 1.185, 0.466, 0.171, toast, 0.079)
    B(g, 0, 1.884, 0.575, 0.765, 0.074, 0.018, sugar)
  }
  chair(16.47, -2.032, 0.658, -pi / 2 - 0.224, tea)
  chair(17.28, 2.517, 0.897, pi / 2 - 0.28, green)
  chair(17.94, 0.147, 2.339, -0.187, tea)
  let floorpot = drop(18.72, 4.069, 0, -2.144)
  vase(floorpot, 0, 0, 0, 1.88, terra, true)
  let matcat = drop(19.53, 3.641, 0.018, -0.596, 0.234)
  ao(matcat, 0, 0, 0, 2.689, 2.519)
  C(matcat, 0, 0.134, 0, 0.965, 0.904, 0.255, "#a74a35")
  ring(matcat, 0, 0.245, 0, 0.82, 0.188, candy)
  C(matcat, 0, 0.27, 0, 0.766, 0.741, 0.079, sugar)
  let cat = drop(20.438, 3.599, 0.312, -0.569, 0.352)
  let body = ball(cat, 0.105, 0.294, -0.129, 0.624, 0.377, 0.521, ochre)
  ball(cat, 0.179, 0.205, 0.068, 0.545, 0.248, 0.373, cream)
  let head = G(cat, -0.253, 0.323, 0.31)
  head.rotation.y = -0.096
  ball(head, 0, 0, 0, 0.389, 0.332, 0.277, ochre)
  for (let i of [-1, 1]) {
    let e = C(head, i * 0.229, 0.277, 0.005, 0.012, 0.169, 0.282, ochre, 4)
    e.rotation.z = -i * 0.248
    ball(head, i * 0.216, 0.242, 0.101, 0.076, 0.101, 0.053, candy)
    ball(head, i * 0.099, -0.091, 0.227, 0.124, 0.086, 0.064, white)
    ball(head, i * 0.153, 0.009, 0.249, 0.067, 0.014, 0.014, ink).rotation.z = i * 0.095
    ball(head, i * 0.251, -0.048, 0.208, 0.049, 0.029, 0.017, candy)
    ball(cat, i * 0.127 - 0.22, 0.072, 0.571, 0.134, 0.079, 0.111, cream)
  }
  ball(head, 0, -0.05, 0.291, 0.032, 0.023, 0.02, ink)
  for (let j = -1; j <= 1; j++) ball(head, j * 0.084, 0.188, 0.217, 0.022, 0.07, 0.017, nut)
  let tail = G(cat, 0.477, 0.116, 0.119)
  for (let i = 0; i < 12; i++)
    ball(
      tail,
      0.188 * cos(i * 0.275),
      0.04,
      0.437 * sin(i * 0.201),
      0.124,
      0.126,
      0.113,
      i >= 9 ? cream : i % 4 < 2 ? ochre : wood,
    )
  let kettle = drop(21.48, -2.857, 1.556, -3.079)
  ball(kettle, 0, 0.262, 0, 0.339, 0.245, 0.335, cream)
  ring(kettle, 0, 0.522, 0, 0.219, 0.036, ink).rotation.x = 0
  C(kettle, 0, 0.495, 0, 0.144, 0.2, 0.08, red)
  ball(kettle, 0, 0.574, 0, 0.058, 0.071, 0.058, nut)
  C(kettle, 0.304, 0.321, 0, 0.075, 0.123, 0.336, cream).rotation.z = -0.935
  let runner = drop(22.37, 0.148, 1.629, 0.722, 0, 0.238)
  B(runner, 0, 0, 0, 1.696, 0.026, 2.138, cream)
  for (let j of [-1, 1]) {
    B(runner, 0, -0.284, j * 1.062, 1.706, 0.576, 0.043, cream)
    for (let k of [-1, 1]) {
      B(runner, k * 0.734, 0.016, 0, 0.041, 0.011, 2.114, red)
      B(runner, k * 0.734, -0.287, 1.092, 0.041, 0.562, 0.012, red)
    }
  }
  let baos = drop(23.199, 0.152, 1.646, 0.663, -0.128)
  basket(baos, 0, 0, 0, 1.025)
  let lid = G(baos, 0, 0.611, 0)
  C(lid, 0, 0.08, 0, 0.773, 0.777, 0.144, toast)
  ring(lid, 0, 0.151, 0, 0.709, 0.037, nut)
  for (let j = -4; j <= 4; j++)
    B(
      lid,
      0,
      0.158,
      j * 0.135,
      1.36 * Math.sqrt(1 - (j / 5) ** 2),
      0.034,
      0.118,
      j % 2 ? sugar : "#ecb16d",
    )
  B(lid, 0, 0.235, 0, 0.381, 0.167, 0.118, nut, 0.044)
  let fumes = []
  for (let i = 0; i < 17; i++) {
    let a = ball(
      baos,
      0,
      0.7,
      0,
      0.16,
      0.16,
      0.16,
      new T.MeshBasicMaterial({
        color: white,
        transparent: true,
        opacity: 0.21,
        depthWrite: false,
      }),
    )
    a.castShadow = false
    fumes.push(a)
  }
  function plate(t, x, z, a) {
    let g = drop(t, x, 1.617, z, a)
    ao(g, 0, 0.003, 0, 1.124, 1.454)
    C(g, 0, 0.061, 0, 0.509, 0.393, 0.091, white)
    ring(g, 0, 0.111, 0, 0.462, 0.016, tea)
    for (let i = -1; i < 2; i++) bun(g, 0.076 * cos(i * 3.14), 0.106, 0.194 * i, 1.06)
    for (let k of [-1, 1])
      C(g, -0.069, 0.154, k * 0.048 + 0.562, 0.025, 0.015, 1.038, nut).rotation.z = pi / 2
  }
  plate(24.45, -0.996, 0.784, -1.534)
  plate(25.275, 1.386, 0.642, -1.505)
  let bowl1 = drop(26.167, 0.246, 1.646, 1.442)
  C(bowl1, 0, 0.068, 0, 0.237, 0.175, 0.124, red)
  C(bowl1, 0, 0.134, 0, 0.211, 0.212, 0.019, "#60342c")
  for (let i = 0; i < 10; i++)
    B(
      bowl1,
      R(-0.132, 0.132),
      0.151,
      R(-0.117, 0.118),
      0.042,
      0.017,
      0.026,
      i % 3 ? green : gold,
    ).rotation.y = R(-2, 2)
  mug(drop(27.03, -1.142, 1.62, -0.004), 0, 0, 0, 0.992, red)
  mug(drop(27.725, 1.751, 1.62, 1.39), 0, 0, 0, 1.104, mint)
  vase(drop(28.493, 0.957, 1.625, -0.037), 0, 0, 0, 0.608, cream, true)
  let lamp = drop(30.026, -1.896, 3.981, 1.833, 0, 0.569)
  C(lamp, 0, 6.3, 0, 0.025, 0.025, 12.47, nut)
  C(lamp, 0, 0.107, 0, 0.103, 0.178, 0.359, nut)
  C(lamp, 0, -0.115, 0, 0.183, 0.72, 0.37, "#ff8b31")
  ring(lamp, 0, -0.293, 0, 0.697, 0.045, wood)
  ball(lamp, 0, -0.334, 0, 0.213, 0.183, 0.217, new T.MeshBasicMaterial({ color: "#fff7bc" }))
  let bulb = new T.PointLight(0xffad43, 0, 6)
  obj(lamp, bulb, 0, -0.716, 0)
  let stools = drop(31.019, 3.618, 0, 2.801, 0.29)
  ao(stools, 0, 0, 0, 2.2, 2.09)
  for (let j of [-1, 1])
    for (let k of [-1, 1]) B(stools, j * 0.356, 0.47, k * 0.362, 0.109, 0.888, 0.134, wood, 0.02)
  C(stools, 0, 0.936, 0, 0.663, 0.643, 0.153, toast)
  let fruit = drop(32.68, 3.648, 1.024, 2.798)
  bowl(fruit, 0, 0, 0, 1.373, tea)
  for (let j = 0; j < 8; j++) {
    let u = (pi * j) / 4
    ball(fruit, 0.308 * cos(u), 0.525, 0.308 * sin(u), 0.149, 0.16, 0.149, j % 3 == 1 ? red : gold)
  }
  ball(fruit, 0, 0.64, 0, 0.22, 0.201, 0.219, "#fc7c25")
  ball(fruit, 0.081, 0.858, 0, 0.139, 0.046, 0.072, leaf).rotation.z = 0.343
  let direction = new T.Vector3(0.774, 0.861, 1).normalize()
  let tour = [
    [0, -0.673, 1.169, -2.491, 6.374],
    [4.62, 2.214, 1.396, -2.954, 6.321],
    [7.56, 2.45, 1.09, -3.023, 5.689],
    [10.51, -2.443, 1.13, -1.846, 6.075],
    [12.76, -2.981, 1.063, 0.411, 6.108],
    [14.645, -1.534, 0.802, 0.897, 8.772],
    [17.1, 0.018, 0.516, 0.704, 8.9],
    [18.3, 0.745, 0.516, 0.628, 8.213],
    [20.89, 2.756, 0.395, -0.636, 5.79],
    [22.15, 2.158, 0.55, -0.372, 5.998],
    [23.88, 0.296, 1.257, 0.582, 5.762],
    [26.725, 0.231, 1.188, 0.927, 4.374],
    [28.529, 0.156, 1.292, 0.756, 5.147],
    [31.65, 0.416, 0.995, 0.262, 8.943],
    [33.033, 0.626, 0.898, 0.397, 9.16],
    [35.341, 0.081, 0.964, 0.197, 9.548],
    [39.84, 0.293, 1.17, 0.563, 6.976],
  ]
  function look(t) {
    let j = max(0, tour.findIndex((e) => e[0] > t) - 1),
      A = tour[j],
      D = tour[j + 1],
      u = (t - A[0]) / (D[0] - A[0])
    let [_, x, y, z, w] = A.map((a, k) => mix(a, D[k], smooth(u)))
    let target = new T.Vector3(x, y + 0.191 * w, z)
    cam.left = -w / 2
    cam.right = w / 2
    cam.top = (w * 8) / 9
    cam.bottom = (-w * 8) / 9
    cam.updateProjectionMatrix()
    cam.position.copy(target).addScaledVector(direction, 26)
    cam.lookAt(target)
  }
  let dust = []
  for (let i = 0; i < 118; i++) {
    let d = ball(
      sc,
      0,
      0,
      0,
      0.019,
      0.019,
      0.019,
      new T.MeshBasicMaterial({ color: "#ffffc7", transparent: true, opacity: 0.569 }),
    )
    d.castShadow = false
    dust.push([d, R(-4, 4), R(0.06, 5.3), R(-3.94, 3.06)])
  }
  window.landing = times
  return (t) => {
    look(t)
    for (let [a, b, x, y, z, h] of actions) {
      let u = (t - b) / 0.37
      a.visible = u > 0
      if (!a.visible) continue
      let v = clamp(u),
        tail = max(0, u - 1)
      a.position.y =
        y + h * (1 - v * v) * (1 - v * 0.64) + 0.051 * abs(sin(tail * 4.3)) * Math.exp(-tail * 5.5)
      a.scale.setScalar(0.69 + 0.31 * smooth(v) + 0.051 * sin(tail * 6.2) * Math.exp(-tail * 4.7))
    }
    let v = smooth((t - 24.1) / 1.41)
    lid.position.set(-0.176 * v, 0.705 + 0.668 * sin(v * pi) + v * 0.858, -0.425 * v)
    lid.rotation.x = -0.626 * v
    lid.scale.setScalar(1 - smooth((v - 0.56) / 0.44))
    lid.visible = v < 0.999
    fumes.forEach((d, i) => {
      let e = (i * 0.813 + t * 0.694) % 1
      d.position.set(
        0.27 * sin(2 * t + i * 4.28) + 0.14 * e,
        0.594 + e * 1.21,
        0.245 * cos(2 * t + i),
      )
      d.material.opacity = 0.214 * sin(e * pi) * v
      d.scale.setScalar(0.039 + 0.129 * e)
    })
    bulb.intensity = 4 * smooth((t - 30.32) / 0.484)
    lamp.rotation.z = sin((t - 30) * 5.7) * 0.035 * Math.exp(-max(0, t - 30))
    body.scale.y = 0.368 + 0.019 * sin(2.458 * t)
    tail.rotation.z = 0.206 * sin(t * 2.916) + 0.12
    head.rotation.x = 0.062 * sin(2.458 * t + 0.35)
    dust.forEach(([d, x, y, z], i) => {
      d.position.set(x + 0.17 * sin(t + i), y + 0.24 * cos(t * 0.544 + i), z + 0.1 * sin(t))
      d.material.opacity = 0.55 * (0.5 + 0.49 * sin(t * 2.43 + i * 1.93))
    })
    r.render(sc, cam)
  }
}

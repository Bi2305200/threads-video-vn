export async function build(T, canvas, w, h) {
  const ren = new T.WebGLRenderer({
    canvas,
    antialias: true,
    preserveDrawingBuffer: true,
    powerPreference: "high-performance",
  })
  ren.setSize(w, h, false)
  ren.shadowMap.enabled = true
  ren.shadowMap.type = T.PCFSoftShadowMap
  const sc = new T.Scene(),
    cam = new T.PerspectiveCamera(74, w / h, 0.04, 210),
    pi = Math.PI,
    { sin, cos, abs, floor } = Math
  let seed = 8323
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647,
    R = (a, b) => a + (b - a) * rnd(),
    one = (a) => a[floor(a.length * rnd())]
  const sky = new T.Mesh(
    new T.SphereGeometry(175, 36, 24),
    new T.ShaderMaterial({
      side: T.BackSide,
      depthWrite: false,
      vertexShader:
        "varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",
      fragmentShader:
        "varying vec3 p;void main(){vec3 d=normalize(p);vec3 c=mix(vec3(0.99,0.90,0.766),vec3(0.35,0.824,1.),smoothstep(-.15,.16,d.y));c=mix(c,vec3(.155,.55,.99),smoothstep(.11,.65,d.y));c=mix(c,vec3(.43,.775,.97),smoothstep(.17,.62,-d.y));float a=distance(d,normalize(vec3(-.34,.18,-1.)));c+=vec3(.6,.246,.045)*exp(-a*5.6)+vec3(.5,.39,.23)*exp(-a*a*490.);gl_FragColor=vec4(c,1.);}",
    }),
  )
  sc.add(sky)
  sc.fog = new T.FogExp2(0xfff2dd, 0.034)
  let sun = new T.DirectionalLight(0xffecbd, 2.06)
  sun.target.position.set(0, 0, -66)
  sun.position.set(-50, 74, -95)
  sun.castShadow = true
  Object.assign(sun.shadow.camera, {
    left: -81,
    right: 81,
    top: 80,
    bottom: -80,
    near: 3,
    far: 216,
  })
  sun.shadow.mapSize.set(4096, 4096)
  sun.shadow.bias = -0.00013
  sun.shadow.normalBias = 0.023
  sun.shadow.camera.updateProjectionMatrix()
  sc.add(sun, sun.target, new T.HemisphereLight(0xfffcff, 0xc3b4ff, 1.78))
  const data = [[], [], []],
    bmat = new T.Matrix4(),
    vec = new T.Vector3(),
    qua = new T.Quaternion(),
    rot = new T.Euler()
  function B(x, y, z, a, b, c, col, rz = 0, ry = 0, rx = 0, l = 0) {
    qua.setFromEuler(rot.set(rx, ry, rz))
    bmat.compose(vec.set(x, y, z), qua, new T.Vector3(a, b, c))
    data[l].push([bmat.clone(), new T.Color(col).multiplyScalar(l == 1 ? 1 : R(0.937, 1.04))])
  }
  function crystal(x, y, z, n, c) {
    B(x, y, z, n, n * 1.2, n, c, 0.76, 0.7, 0.09, 1)
  }
  const autumn = ["#fa6234", "#ff8a35", "#ffc145", "#ff4739", "#ffad25"]
  const grass = ["#95d85b", "#92ce57", "#8ccc45", "#a4db54", "#76be49"],
    flowers = ["#fef8dd", "#ffa631", "#ff6f80", "#fff7b9", "#ffa5c9"],
    pink = ["#ff7eb0", "#ffb0cb", "#f56190", "#ffcdda", "#ff8fbc"],
    cedar = ["#056c69", "#3e9d71", "#1a8577", "#289476"],
    stone = ["#676684", "#736075", "#625874", "#866777", "#836e7e"]
  function tree(x, y, z, s, leaf = pink) {
    let ang = R(-0.18, 0.18)
    B(x, y + 1.45 * s, z, s * 0.58, 3.27 * s, 0.53 * s, "#683a3b", ang)
    for (let j = -1; j <= 1; j++) {
      let u = x + j * 1.21 * s - ang * s,
        v = y + s * (3.7 - abs(j) * 0.89),
        p = z + R(-0.6, 0.6) * s
      B(x + 0.57 * (u - x), v - 0.86 * s, p, 0.32 * s, 2.24 * s, 0.35 * s, "#854436", -j * 0.8)
      for (let k = 0; k < 27; k++) {
        let a = R(-1.34, 1.34),
          b = R(-1.15, 1.15),
          d = R(-0.6, 0.55) - 0.3 * (a * a + b * b)
        let r = R(0.49, 1.04) * s
        B(u + a * s, v + s * d, p + b * s, r, r * R(0.61, 0.97), r, one(leaf))
      }
      for (let k = 0; k < 33; k++)
        B(
          u + R(-1.72, 1.72) * s,
          v + R(-1.34, 0.68) * s,
          p + R(-1.58, 1.58) * s,
          0.17 * s,
          0.115 * s,
          0.18 * s,
          one(leaf),
        )
    }
  }
  function lamp(x, y, z, h = 1) {
    B(x, y + 0.08, z, 0.53, 0.16, 0.53, "#433553")
    B(x, y + 0.49 * h, z, 0.265, 0.93 * h, 0.265, "#a14931")
    B(x, y + h, z, 0.69, 0.14, 0.69, "#583346")
    B(x, y + h + 0.315, z, 0.447, 0.548, 0.447, "#fff1a1", 0, 0, 0, 1)
    for (let a of [-1, 1])
      for (let b of [-1, 1])
        B(x + 0.226 * a, y + h + 0.304, z + b * 0.226, 0.045, 0.555, 0.045, "#a9552f")
    B(x, y + h + 0.669, z, 0.8, 0.15, 0.8, "#3c3c52")
    B(x, y + h + 0.798, z, 0.51, 0.14, 0.51, "#54445f")
    B(x, y + h + 0.917, z, 0.17, 0.21, 0.17, "#f3aa39")
  }
  function flower(x, y, z) {
    let a = R(0.19, 0.43)
    B(x, y + a * 0.5, z, 0.052, a, 0.042, "#399733")
    B(x + 0.069, y + 0.1, z, 0.17, 0.068, 0.071, "#56a531", 0.7)
    B(x, y + a, z, 0.217, 0.11, 0.209, one(flowers), 0, R(-1, 1))
    B(x, y + a + 0.053, z, 0.092, 0.075, 0.078, "#ffb016")
  }
  function arch(x, y, z, s = 1) {
    for (let i of [-1, 1]) {
      let u = x + 1.85 * i * s
      B(u, y + 2.07 * s, z, 0.37 * s, 4.2 * s, 0.37 * s, "#d93723", -0.032 * i)
      B(u - 0.06 * i, y + 0.36 * s, z, 0.52 * s, 0.72 * s, 0.52 * s, "#473549")
      B(u - 0.06 * i, y + 0.8 * s, z, 0.47 * s, 0.132 * s, 0.47 * s, "#ffb537")
      B(u, y + 3.85 * s, z, 0.49 * s, 0.17 * s, 0.51 * s, "#ffe6ac")
      B(x + 2.54 * i * s, y + 4.328 * s, z, 1.32 * s, 0.228 * s, 0.73 * s, "#254255", 0.144 * i)
      let t = x + 2.55 * s * i
      B(t, y + 3.77 * s, z, 0.045, 0.79 * s, 0.048, "#38292f")
      B(t, y + 3.12 * s, z, 0.44 * s, 0.647 * s, 0.44 * s, "#fa4126")
      B(t, y + 3.149 * s, z, 0.484 * s, 0.375 * s, 0.474 * s, "#ffc954", 0, 0, 0, 1)
      B(t, y + 2.66 * s, z, 0.076, 0.294, 0.078, "#f04226")
    }
    B(x, y + 3.28 * s, z, 5.15 * s, 0.198 * s, 0.258 * s, "#e6422a")
    B(x, y + 4.052 * s, z, 5.7 * s, 0.292 * s, 0.47 * s, "#de4224")
    B(x, y + 4.24 * s, z, 4.22 * s, 0.208 * s, 0.732 * s, "#344754")
    B(x, y + 3.67 * s, z, 0.58 * s, 0.96 * s, 0.45 * s, "#71333d")
    crystal(x, y + 3.672 * s, z + 0.26 * s, 0.256 * s, "#ffdb4b")
  }
  function isle(x, y, z, size, type = 0) {
    let r = size
    B(x, y - 0.42, z, r * 1.89, 0.83, r * 1.72, "#80704e")
    B(x, y - 0.091, z, 1.95 * r, 0.197, 1.81 * r, one(grass))
    for (let i = 0; i < 24; i++) {
      let dx = R(-0.834, 0.834) * r,
        dz = R(-0.79, 0.79) * r,
        d = R(0.46, 1.3) * r * (1.87 - Math.hypot(dx, dz) / r),
        a = R(0.24, 0.62) * r
      B(x + dx, y - 0.47 - d / 2, z + dz, a, d, a, one(stone))
      if (i % 3 == 0) B(x + dx, y - 0.22, z + dz, a * 0.97, 0.472, a * 1.068, one(grass))
    }
    if (type === 1) tree(x, y, z, r * 0.463, one([pink, pink, cedar]))
    if (type === 2) {
      let b = r * 0.24
      for (let i = 0; i < 3; i++) {
        let a = b * (4.8 - i * 0.83),
          v = y + i * b * 2.48
        B(x, v + 1.25 * b, z, a, 2.48 * b, a, "#ffdb9c")
        for (let k = -1; k <= 1; k++)
          for (let sign of [-1, 1]) {
            B(
              x + sign * a * 0.505,
              v + b,
              z + 0.37 * a * k,
              0.18 * b,
              2.24 * b,
              0.24 * b,
              "#b53b27",
            )
            B(
              x + 0.37 * a * k,
              v + b,
              z + sign * a * 0.505,
              0.26 * b,
              2.24 * b,
              0.18 * b,
              "#b53b27",
            )
          }
        for (let j = 0; j < 4; j++)
          B(
            x,
            v + b * (2.06 + j * 0.22),
            z,
            a + b * (2 - j * 0.83),
            0.26 * b,
            a + b * (2 - j * 0.83),
            j == 0 ? "#c23726" : "#204455",
          )
      }
      B(x, y + b * 8.16, z, 0.23 * b, 2.43 * b, 0.23 * b, "#d0842b")
      crystal(x, y + b * 9.19, z, 0.34 * b, "#fbba37")
    }
    if (type != 3)
      for (let j = 0; j < 12; j++) flower(x + R(-0.92, 0.92) * r, y, z + R(-0.836, 0.836) * r)
    if (type === 1 || type === 2) {
      for (let t = 0; t < 4; t++)
        B(
          x - 0.6 + t * 0.322,
          y - 8.74,
          z + 0.931 * r,
          0.35,
          17.58 + 0.11 * rnd(),
          0.23,
          one(["#49d7fc", "#86e9fc", "#a9ecf8"]),
          0,
          0,
          0,
          1,
        )
    }
  }
  for (let i = 0; i < 44; i++) {
    let side = i % 2 === 0 ? -1 : 1
    let x = side * R(13, 27),
      z = 9 - i * 4.05
    isle(x, R(-8, 2), z, R(2.87, 6.4), i % 4 == 2 || i % 7 == 0 ? 2 : 1)
  }
  for (let i = 0; i < 320; i++) {
    let x = R(-49, 49),
      y = R(-24, -11),
      z = R(-204, 15)
    for (let j = 0; j < 5; j++)
      B(
        x + R(-4, 4),
        y + R(-1.7, 1.7),
        z + R(-4, 4),
        R(3, 10),
        R(1.21, 4),
        R(3, 9),
        one(["#fffdf2", "#ffffff", "#def4ff"]),
        0,
        0,
        0,
        1,
      )
  }
  const X = (i) => 2.52 * sin(i * 0.475) - 1.83 * cos(i * 0.193),
    Y = (i) => 0.79 * sin(0.48 * i) - 0.82 * cos(0.255 * i),
    Z = (i) => -4.36 * i
  const gate = [0, 7, 13, 19, 26, 32, 38],
    rail = [6, 7, 8, 12, 13, 18, 19, 20, 25, 26, 27, 31, 32, 33]
  for (let i = -2; i <= 41; i++) {
    let x = X(i),
      y = Y(i),
      z = Z(i),
      wide = gate.includes(i),
      wood = rail.includes(i),
      s = wide ? 3.51 : wood ? 2.17 : R(1.31, 1.69)
    if (wide) {
      isle(x, y - 0.13, z, s, 3)
      arch(x, y, z, 1.12)
      for (let d of [-1, 1]) {
        tree(x + d * 4.11, y - 0.14, z - 0.21, 1.19, i == 19 ? cedar : i >= 25 ? autumn : pink)
        lamp(x + d * 1.79, y, z + 1.634, 0.91)
      }
    }
    if (wood) {
      for (let j = -5; j < 6; j++) {
        B(
          x,
          y - 0.097,
          z + 0.4 * j,
          s * 2,
          0.192,
          0.391,
          one(["#df884c", "#e79b5a", "#ffaf6b", "#df7f45"]),
        )
      }
      for (let d of [-1, 1]) {
        B(x + 1.85 * d, y - 0.27, z, 0.284, 0.47, 4.5, "#833528")
        if (!wide) {
          B(x + 1.956 * d, y + 0.35, z, 0.189, 0.174, 4.4, "#da3525")
          B(x + 1.956 * d, y + 0.75, z, 0.23, 0.14, 4.44, "#b83223")
          B(x + 1.956 * d, y + 0.84, z, 0.22, 0.044, 4.44, "#f69647")
          for (let j of [-1, 1]) {
            B(x + 1.96 * d, y + 0.37, z + 1.56 * j, 0.222, 1.34, 0.226, "#c5371c")
            B(x + 1.96 * d, y + 1.04, z + 1.56 * j, 0.296, 0.127, 0.285, "#f8aa37")
          }
        }
      }
    } else {
      if (!wide) isle(x, y - 0.08, z, s, 0)
      for (let j = -2; j <= 2; j++)
        for (let k = -2; k <= 2; k++) {
          let a = j * 0.48,
            b = k * 0.488
          let col =
            i > 13 && i < 19
              ? one(["#ffbc87", "#ffcc98", "#ffb274"])
              : one(["#fce4be", "#f6d398", "#ffe4ad", "#f8d7a4", "#e6c594"])
          B(x + a, y - 0.061, z + b, 0.474, 0.146, 0.48, col)
          for (let l = 0; l < 3; l++)
            B(
              x + a + R(-0.18, 0.18),
              y + 0.014,
              z + b + R(-0.165, 0.165),
              R(0.046, 0.097),
              0.003,
              0.06,
              one(["#ebc88e", "#ffe8b5"]),
            )
        }
      for (let j = 0; j < 6; j++)
        flower(x + one([1, -1]) * R(1.21, s * 0.953), y - 0.06, z + R(-1.1, 1.1))
      for (let sgn of [-1, 1])
        B(x + 0.163 * sgn, y + 0.025, z + 0.07, 0.44, 0.02, 0.153, "#fffdf4", 0, -sgn * 0.623)
      if (i % 3 == 2) lamp(x + 1.37 * (i % 2 ? 1 : -1), y - 0.07, z - 0.89, 0.769)
    }
    if (i > 12 && i <= 18) {
      for (let d of [-1, 1]) {
        let f = x + d * 6.45
        for (let e = 0; e < 11; e++) {
          B(
            f + R(-1.66, 1.66),
            -3,
            z + R(-2.6, 2.6),
            R(1.2, 2.1),
            R(11, 20),
            R(1.12, 2.32),
            one(stone),
          )
        }
        for (let k = 0; k < 7; k++)
          B(
            x + d * 3.65,
            -4,
            z - 0.72 + k * 0.27,
            0.42,
            15,
            0.277,
            one(["#48bce7", "#4cd6fe", "#86e7fb", "#bef8ff"]),
            0,
            0,
            0,
            1,
          )
        lamp(f - 3.26 * d, y - 0.21, z - 0.68, 1.408)
      }
    } else if (i % 2 == 0 && !wide) {
      let d = i % 4 == 2 ? 1 : -1,
        a = x + d * R(6.4, 8.4),
        b = R(-2.65, -0.1)
      isle(a, y + b, z, 2.67, 0)
      tree(a, y + b, z, 1.49, i % 8 == 2 ? cedar : i > 20 ? autumn : pink)
      lamp(a - 1.82 * d, y + b, z + 0.89)
    }
  }
  const unit = new T.BoxGeometry(1, 1, 1)
  for (let k = 0; k < 2; k++) {
    let a = data[k],
      mat =
        k == 1
          ? new T.MeshBasicMaterial({ color: 0xffffff })
          : new T.MeshLambertMaterial({ color: 0xffffff })
    let mesh = new T.InstancedMesh(unit, mat, a.length)
    a.forEach(([m, col], i) => {
      mesh.setMatrixAt(i, m)
      mesh.setColorAt(i, col)
    })
    mesh.castShadow = k == 0
    mesh.receiveShadow = k == 0
    mesh.frustumCulled = false
    sc.add(mesh)
  }
  let petals = new T.InstancedMesh(unit, new T.MeshBasicMaterial({ color: 0xffc4d3 }), 540)
  sc.add(petals)
  petals.frustumCulled = false
  let petalsA = Array.from({ length: 540 }, (_, i) => [
    R(-6.9, 6.9),
    R(0, 10),
    R(-168, 2),
    R(0.032, 0.093),
    R(0, 20),
  ])
  let gold = new T.MeshStandardMaterial({
    color: 0xffb000,
    metalness: 0.21,
    roughness: 0.27,
    emissive: 0x953600,
    emissiveIntensity: 0.75,
  })
  let light = new T.MeshBasicMaterial({ color: 0xffffa9 })
  function star(s, d, mat) {
    let shape = new T.Shape()
    for (let i = 0; i < 10; i++) {
      let a = (i * pi) / 5 + pi / 2,
        r = s * (i % 2 ? 0.54 : 1)
      if (i == 0) shape.moveTo(r * cos(a), r * sin(a))
      else shape.lineTo(r * cos(a), r * sin(a))
    }
    shape.closePath()
    return new T.Mesh(
      new T.ExtrudeGeometry(shape, {
        depth: d,
        bevelSegments: 2,
        bevelSize: s * 0.087,
        bevelThickness: s * 0.073,
      }),
      mat,
    )
  }
  let stars = []
  for (let i = 1; i < 39; i++) {
    let g = new T.Group(),
      m = star(0.296, 0.065, gold),
      k = star(0.184, 0.078, light)
    k.position.z = 0.034
    g.add(m, k)
    sc.add(g)
    stars.push(g)
  }
  const seg = 0.795
  ren.shadowMap.autoUpdate = false
  ren.shadowMap.needsUpdate = true
  let spark = new T.InstancedMesh(unit, new T.MeshBasicMaterial({ color: 0xffdf55 }), 20)
  spark.frustumCulled = false
  sc.add(spark)
  return (t) => {
    let l = 0.302 + t / seg,
      i = floor(l),
      u = l - i,
      leap = rail.includes(i) && rail.includes(i + 1) ? 0.09 : 0.725
    let jump = 4 * u * (1 - u) * leap
    let z = Z(l),
      x = X(l),
      y = Y(l) + 1.756 + jump
    cam.position.set(x, y, z)
    cam.rotation.order = "YXZ"
    cam.rotation.y = -Math.atan2(X(l + 0.89) - x, 3.88) * 0.73
    cam.rotation.x = -0.233 - 0.076 * jump + 0.02 * cos(l * 1.21) + 0.046 * (Y(l + 1.18) - Y(l))
    cam.rotation.z = 0.023 * sin(2 * pi * l) + 0.018 * sin(l * 0.475)
    sky.position.copy(cam.position)
    stars.forEach((s, k) => {
      let n = k + 1,
        q = n - l,
        d = Math.min(1, Math.max(0, (q - 0.25) * 3.3))
      s.visible = d > 0 && q < 9
      s.position.set(X(n), Y(n) + 0.921 + 0.081 * cos(4 * t + n) + 0.79 * (1 - d), Z(n))
      s.rotation.y = sin(t * 3.73 + k * 0.51) * 0.92
      s.rotation.z = 0.21 * sin(t * 2.99 + k)
      s.scale.setScalar(0.38 + 0.62 * d)
    })
    petalsA.forEach(([a, b, c, s, r], j) => {
      b = ((b - 1.19 * t + 100) % 10) - 2.31
      bmat.compose(
        vec.set(a + 1.75 * cos(r + 1.32 * t) + X(-c / 4.36), b, c + sin(t + r)),
        qua.setFromEuler(rot.set(t * 3.4 + r, r + t, t * 2.8 + r)),
        new T.Vector3(s, s * 0.19, s * 0.674),
      )
      petals.setMatrixAt(j, bmat)
    })
    petals.instanceMatrix.needsUpdate = true
    let n = Math.ceil(l + 0.25) - 1,
      dt = l + 0.25 - n
    for (let j = 0; j < 20; j++) {
      let a = j * 2.4,
        r = 0.14 + dt * (2.29 + 0.78 * sin(j * 9.11)),
        u = Math.max(0, 0.055 - 0.14 * dt)
      bmat.compose(
        vec.set(X(n) + r * cos(a), Y(n) + 1.7 + r * sin(a), Z(n) - dt * 4.45 - 0.25),
        qua.setFromEuler(rot.set(j, a, t)),
        new T.Vector3(u, u, 0.71 * u),
      )
      spark.setMatrixAt(j, bmat)
    }
    spark.instanceMatrix.needsUpdate = true
    ren.render(sc, cam)
  }
}

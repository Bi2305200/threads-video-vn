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
  let seed = 328975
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
        "varying vec3 p;void main(){vec3 d=normalize(p);vec3 c=mix(vec3(1.,.816,.65),vec3(.974,.65,.625),smoothstep(-.15,.16,d.y));c=mix(c,vec3(.28,.418,.804),smoothstep(.11,.65,d.y));c=mix(c,vec3(.43,.775,.97),smoothstep(.17,.62,-d.y));float a=distance(d,normalize(vec3(-.34,.18,-1.)));c+=vec3(.6,.246,.045)*exp(-a*5.6)+vec3(.5,.39,.23)*exp(-a*a*490.);gl_FragColor=vec4(c,1.);}",
    }),
  )
  sc.add(sky)
  sc.fog = new T.FogExp2(0xffdacd, 0.026)
  let sun = new T.DirectionalLight(0xffdeaf, 1.9)
  sun.target.position.set(0, 0, -84)
  sun.position.set(-39, 72, -107)
  sun.castShadow = true
  Object.assign(sun.shadow.camera, {
    left: -105,
    right: 105,
    top: 105,
    bottom: -105,
    near: 3,
    far: 216,
  })
  sun.shadow.mapSize.set(4096, 4096)
  sun.shadow.bias = -0.00013
  sun.shadow.normalBias = 0.023
  sun.shadow.camera.updateProjectionMatrix()
  sc.add(sun, sun.target, new T.HemisphereLight(0xe1eeff, 0xc1b5ff, 1.6))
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
  const frost = ["#d7f8ff", "#eafaff", "#f1fcff", "#f6fdff"],
    ice = ["#779dcd", "#689cc0", "#98c5e8", "#65bcc7", "#628eb7"],
    pine = ["#207785", "#338388", "#259d91", "#135f66"],
    wood = "#7e4034",
    trim = "#5b3443"
  function fir(x, y, z, r) {
    B(x, y + 0.73 * r, z, 0.35 * r, 1.49 * r, 0.35 * r, wood)
    for (let i = 0; i < 5; i++) {
      let a = (1.04 - i * 0.181) * r,
        t = y + (0.979 + i * 0.66) * r
      for (let j = 0; j < 2; j++) {
        B(x, t, z, a * 1.875, 0.655 * r, a * 1.278, one(pine), 0, 0.785 * j)
        B(x, t + 0.397 * r, z, a * 1.776, 0.281 * r, a * 1.18, one(frost), 0, 0.785 * j)
      }
      for (let j = 0; j < 5; j++) {
        let u = i + j * 1.257,
          d = a * 0.9
        B(
          x + d * cos(u),
          t - 0.07 * r,
          z + d * sin(u),
          0.112 * r,
          0.138 * r,
          0.112 * r,
          one(["#ff6565", "#fff791", "#ffc75e"]),
          0,
          0,
          0,
          1,
        )
      }
    }
    crystal(x, y + 4.42 * r, z, 0.226 * r, "#ffcd43")
  }
  function hut(x, y, z, r, c) {
    B(x, y + 1.27 * r, z, 3.47 * r, 2.558 * r, 3.031 * r, c)
    for (let j = 0; j < 8; j++)
      B(x, y + (0.07 + j * 0.326) * r, z, 3.544 * r, 0.031 * r, 3.065 * r, wood)
    for (let i of [-1, 1]) {
      let q = x + i * 1.004 * r
      B(q, y + 1.491 * r, z + 1.544 * r, 0.78 * r, 0.99 * r, 0.143 * r, trim)
      B(q, y + 1.491 * r, z + 1.632 * r, 0.598 * r, 0.783 * r, 0.076 * r, "#ffdc74", 0, 0, 0, 1)
      B(q, y + 1.491 * r, z + 1.7 * r, 0.054 * r, 0.843 * r, 0.063 * r, wood)
      B(q, y + 1.491 * r, z + 1.7 * r, 0.663 * r, 0.058 * r, 0.063 * r, wood)
      B(x + i * 1.736 * r, y + 1.467 * r, z, 0.1 * r, 0.97 * r, 1.361 * r, "#ffb448", 0, 0, 0, 1)
      B(x + i * 1.114 * r, y + 3.138 * r, z, 2.882 * r, 0.265 * r, 3.98 * r, trim, -0.625 * i)
      B(x + i * 1.174 * r, y + 3.336 * r, z, 2.88 * r, 0.24 * r, 3.999 * r, "#fffaff", -0.625 * i)
    }
    for (let j = 0; j < 8; j++)
      B(x, y + (2.642 + 0.174 * j) * r, z, (3.39 - j * 0.414) * r, 0.202 * r, 3.07 * r, c)
    B(x, y + 0.912 * r, z + 1.576 * r, 0.793 * r, 1.81 * r, 0.145 * r, wood)
    B(x - 0.201 * r, y + 0.944 * r, z + 1.679 * r, 0.087 * r, 0.087 * r, 0.122 * r, "#ffca31")
    B(x + r, y + 3.814 * r, z - 0.6 * r, 0.437 * r, 1.688 * r, 0.462 * r, wood)
    B(x + r, y + 4.636 * r, z - 0.6 * r, 0.542 * r, 0.15 * r, 0.57 * r, "#f2f3ff")
  }
  function snowman(x, y, z, a) {
    B(x, y + 0.415 * a, z, 0.883 * a, 0.864 * a, 0.823 * a, "#fffefe")
    B(x, y + 1.102 * a, z, 0.68 * a, 0.632 * a, 0.681 * a, "#fffaff")
    B(x, y + 0.833 * a, z, 0.782 * a, 0.17 * a, 0.778 * a, "#f63632")
    B(x - 0.217 * a, y + 0.597 * a, z + 0.432 * a, 0.164 * a, 0.389 * a, 0.07 * a, "#e4361a")
    B(x, y + 1.449 * a, z, 0.779 * a, 0.152 * a, 0.766 * a, "#355370")
    B(x, y + 1.61 * a, z, 0.543 * a, 0.358 * a, 0.571 * a, "#377097")
    B(x, y + 1.811 * a, z, 0.178 * a, 0.161 * a, 0.178 * a, "#ffebb9")
    B(x, y + 1.067 * a, z + 0.464 * a, 0.134 * a, 0.124 * a, 0.318 * a, "#ef6527")
    for (let i of [-1, 1]) {
      B(x + i * 0.139 * a, y + 1.198 * a, z + 0.348 * a, 0.081 * a, 0.092 * a, 0.061 * a, "#393445")
      B(x + i * 0.56 * a, y + 0.598 * a, z, 0.503 * a, 0.087 * a, 0.071 * a, wood, 0.642 * i)
    }
  }
  function mound(x, y, z, r) {
    B(x, y - 0.53, z, 1.915 * r, 1, 1.865 * r, "#6099bb")
    B(x, y - 0.15, z, 2 * r, 0.317, 1.951 * r, one(frost))
    for (let i = 0; i < 14; i++) {
      let dx = R(-0.81, 0.81) * r,
        dz = R(-0.73, 0.73) * r,
        d = R(0.92, 2.19) * r * (1.47 - Math.hypot(dx, dz) / r),
        a = R(0.32, 0.561) * r
      B(x + dx, y - 0.74 - d * 0.5, z + dz, a, d, a, one(ice))
      if (i % 2 == 0) B(x + dx, y - 0.37, z + dz, a * 1.07, 0.442, a * 1.04, one(ice))
    }
    for (let k = 0; k < 6; k++)
      B(x + R(-0.86, 0.86) * r, y - 0.297, z + 0.961 * r, 0.127, R(0.27, 0.88), 0.083, "#bff7ff")
  }
  function fair(x, y, z) {
    for (let i of [-1, 1]) {
      B(x + 2.04 * i, y + 1.868, z, 0.29, 3.826, 0.29, wood)
      for (let j = 0; j < 7; j++)
        B(
          x + 2.04 * i,
          y + 0.371 + j * 0.508,
          z,
          0.314,
          0.218,
          0.318,
          j % 2 ? "#f94741" : "#fff8cb",
        )
      B(x + 2.04 * i, y + 3.831, z, 0.464, 0.155, 0.464, "#ffefea")
    }
    for (let j = -16; j <= 16; j++) {
      let u = j * 0.126,
        t = y + 3.048 + 0.154 * u * u
      B(x + u, t, z, 0.176, 0.048, 0.048, trim, 0.286 * u)
      if (!(j % 2)) {
        B(x + u, t - 0.121, z, 0.062, 0.216, 0.046, trim)
        B(
          x + u,
          t - 0.256,
          z,
          0.157,
          0.194,
          0.168,
          ["#ffb257", "#ff7260", "#f8ee91", "#70ffff"][((j + 16) / 2) % 4],
          0,
          0,
          0,
          1,
        )
      }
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
  const X = (i) => -2.73 * sin(i * 0.436) + 1.54 * cos(i * 0.247),
    Y = (i) => 1.15 * sin(0.383 * i) + 0.7 * cos(i * 0.216),
    Z = (i) => -4.36 * i
  for (let j = 0; j < 83; j++) {
    let k = j % 2 ? -1 : 1,
      x = k * R(13.8, 26),
      y = R(-5, 2.1),
      z = R(-3, 4) - j * 2.41
    mound(x, y, z, 4.69)
    if (j % 4 < 2) hut(x, y, z, R(1.47, 1.938), one(["#c45036", "#d99649", "#aa6445", "#5a9f9d"]))
    else for (let i of [-1, 0, 1]) fir(x + i * 2.439, y, z + R(-2, 2), R(1.3, 2.5))
  }
  for (let i = 0; i < 230; i++) {
    let x = R(-49, 49),
      y = R(-24, -11),
      z = R(-232, 15)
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
  const rail = [4, 5, 6, 10, 11, 12, 13, 18, 19, 20, 24, 25, 26, 31, 32, 33, 38, 39, 40, 41],
    gate = [0, 5, 11, 19, 25, 32, 39, 45]
  for (let i = -2; i <= 47; i++) {
    let x = X(i),
      y = Y(i),
      z = Z(i),
      wide = gate.includes(i),
      planks = rail.includes(i)
    let a = wide ? 3.27 : planks ? 1.87 : R(1.34, 1.69)
    mound(x, y - 0.06, z, a)
    if (wide) fair(x, y, z)
    if (planks) {
      for (let j = -5; j <= 5; j++)
        B(
          x,
          y - 0.085,
          z + j * 0.4,
          3.99,
          0.192,
          0.377,
          one(["#c07847", "#d79356", "#eda769", "#c4845b", "#ca793a"]),
        )
      for (let d of [-1, 1]) {
        B(x + 1.868 * d, y - 0.093, z, 0.236, 0.372, 4.486, wood)
        B(x + 1.868 * d, y + 0.604, z, 0.187, 0.149, 4.363, "#b33a27")
        B(x + 1.868 * d, y + 0.709, z, 0.203, 0.087, 4.365, one(frost))
        for (let j of [-1, 1]) B(x + 1.868 * d, y + 0.376, z + j * 1.67, 0.218, 0.969, 0.215, wood)
      }
    } else {
      let palette = [
        [0x46c8d7, 0x6bdce7, 0x99f1ff],
        [0xb09ce8, 0xb99fe8, 0x9e9bed],
        [0x79c7f6, 0x78b6ef, 0x9ad9fc],
      ][floor((i + 3) / 6) % 3]
      for (let j = -2; j <= 2; j++)
        for (let k = -2; k <= 2; k++) {
          let u = x + j * 0.479,
            v = z + k * 0.478
          B(u, y - 0.062, v, 0.471, 0.154, 0.471, one(palette))
          if (rnd() < 0.364) B(u + 0.08, y + 0.018, v, 0.031, 0.005, 0.263, "#def9ff", 0, -0.69)
        }
      for (let d of [-1, 1]) {
        B(x + 0.153 * d, y + 0.023, z + 0.23, 0.433, 0.024, 0.129, "#ffffff", 0, -d * 0.647)
        B(x + 0.153 * d, y + 0.023, z - 0.213, 0.433, 0.024, 0.129, "#ffffff", 0, -d * 0.647)
      }
    }
    for (let d of [-1, 1]) {
      if (wide) {
        fir(x + 3.339 * d, y - 0.061, z - 0.224, 1.492)
        lamp(x + d * 1.94, y, z + 1.377, 0.957)
      }
      if (!wide && i % 3 === 1 && d === 1) lamp(x + 1.417, y, z + 0.07, 0.772)
      if ((i + 2 + (d == 1 ? 1 : 0)) % 3 == 0) {
        let cx = x + d * R(6.52, 8.23),
          cy = y - R(0.018, 1.913)
        mound(cx, cy, z, 2.832)
        if ((i < 15 || i > 24) && i % 4 < 2)
          hut(cx, cy, z, 1.265, one(["#e24e34", "#f7a44e", "#3aafae"]))
        else {
          fir(cx + 0.703 * d, cy, z - 0.45, R(1.09, 1.948))
          snowman(cx - 1.217 * d, cy, z + 0.745, 1.334)
        }
      }
      if (i >= 14 && i < 19) {
        let u = x + d * 4.56
        for (let j = 0; j < 9; j++)
          B(
            u + d * R(-0.7, 2.4),
            y - 2.66,
            z + R(-2.14, 2.14),
            R(0.61, 1.236),
            R(10.41, 18.49),
            1.19,
            one(ice),
          )
        for (let j = 0; j < 7; j++)
          B(
            x + d * 3.673,
            y - 3.29,
            z - 1.261 + j * 0.383,
            0.403,
            13.671,
            0.384,
            one(["#47b8da", "#5ae5ef", "#bae8ff", "#5acdea"]),
            0,
            0,
            0,
            1,
          )
      }
    }
    if (i % 4 === 2 && !planks) {
      let d = i % 8 == 2 ? -1 : 1
      mound(x + 2.128 * d, y - 0.075, z, 0.963)
      snowman(x + 2.128 * d, y - 0.075, z, 1.041)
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
  let petals = new T.InstancedMesh(unit, new T.MeshBasicMaterial({ color: 0xfffafa }), 830)
  sc.add(petals)
  petals.frustumCulled = false
  let petalsA = Array.from({ length: 830 }, (_, i) => [
    R(-6.9, 6.9),
    R(0, 10),
    R(-208, 2),
    R(0.018, 0.068),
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
  for (let i = 1; i < 48; i++) {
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
    cam.rotation.x = -0.207 - 0.074 * jump + 0.02 * cos(l * 1.21) + 0.046 * (Y(l + 1.18) - Y(l))
    cam.rotation.z = 0.016 * sin(2 * pi * l) + 0.018 * sin(l * 0.475)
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
        new T.Vector3(s, s * 0.715, s * 0.864),
      )
      petals.setMatrixAt(j, bmat)
    })
    petals.instanceMatrix.needsUpdate = true
    let n = Math.ceil(l + 0.25) - 1,
      dt = l + 0.25 - n
    for (let j = 0; j < 20; j++) {
      let a = j * 2.4,
        r = 0.14 + dt * (2.19 + 0.78 * sin(j * 9.11)),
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

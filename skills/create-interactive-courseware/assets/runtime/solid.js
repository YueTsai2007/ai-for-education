// Orthographic projection of a coaxial cylindrical segment. Local axis +x faces viewer.
globalThis.CourseSolid = function (svg) {
  const ns = "http://www.w3.org/2000/svg";
  function element(name, attrs) {
    const el = document.createElementNS(ns, name);
    for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
    svg.append(el);
    return el;
  }
  const faces = [];
  for (const [fill, stroke, alpha] of [
    ["#e9f2ff", "#829aba", 1],
    ["#2471cc", "#144890", 1],
    ["#1366c6", "#144890", 1],
    ["url(#glass)", "#7893af", 0.62],
    ["#eaf3ff", "#6685a5", 0.93],
    ["#1870cd", "#124586", 1],
  ]) {
    faces.push(
      element("path", { fill, stroke, opacity: alpha, "stroke-width": 1.4 }),
    );
  }
  const radius = element("path", {
    stroke: "#fff",
    "stroke-width": 2.3,
    fill: "none",
  });
  const center = element("circle", { r: 3, fill: "white" });
  function project({ yaw, pitch, cut, core, outer, explode = 0 }) {
    if (
      ![yaw, pitch, cut, core, outer, explode].every(Number.isFinite) ||
      yaw < 0 ||
      yaw > 90 ||
      Math.abs(pitch) > 12 ||
      cut < 0 ||
      cut > 1 ||
      core <= 0 ||
      core >= outer ||
      explode < 0 ||
      explode > 1
    )
      throw RangeError("geometry outside domain");
    const rad = Math.PI / 180,
      c = Math.cos(rad * yaw),
      s = Math.sin(rad * yaw),
      u = Math.cos(rad * pitch),
      v = Math.sin(rad * pitch);
    function point(x, y, z) {
      const a = x * c - z * s;
      return [248 + a * u - y * v, 164 + a * v + y * u];
    }
    const back = -150,
      front = 30 + 120 * cut,
      end = front + 65 * explode;
    const r = (107 * core) / outer;
    const pair = (p) => p.map((x) => x.toFixed(3)).join(" ");
    const ring = (x, R) =>
      "M" +
      Array.from({ length: 96 }, (_, i) =>
        pair(
          point(
            x,
            R * Math.sin((i * Math.PI) / 48),
            R * Math.cos((i * Math.PI) / 48),
          ),
        ),
      ).join("L") +
      "Z";
    // The back edge follows its projected half-ring, not a straight chord.
    const side = (x, R) =>
      "M" +
      [
        point(x, -R, 0),
        point(x, R, 0),
        ...Array.from({ length: 49 }, (_, i) => {
          const t = Math.PI * (0.5 - i / 48);
          return point(back, R * Math.sin(t), R * Math.cos(t));
        }),
      ]
        .map(pair)
        .join("L") +
      "Z";
    const shapes = [
      ring(back, 107),
      side(end, r),
      ring(back, r),
      side(front, 107),
      ring(front, 107) + (explode ? ring(front, r) : ""),
      ring(end, r),
    ];
    faces[4].setAttribute("fill-rule", "evenodd");
    shapes.forEach((d, i) => faces[i].setAttribute("d", d));
    const origin = point(end, 0, 0);
    center.setAttribute("cx", origin[0]);
    center.setAttribute("cy", origin[1]);
    radius.setAttribute(
      "d",
      "M" + pair(origin) + "L" + pair(point(end, -r, 0)),
    );
    return origin;
  }
  return project;
};

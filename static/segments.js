const svg = document.querySelector("#segment-chart");
const detail = document.querySelector("#segment-detail");
const units = document.querySelector("#segment-units");
const xAxis = document.querySelector("#segment-x-axis");
const guide = document.querySelector("#segment-guide");
const rotation = document.querySelector("#segment-rotation");
const zoomOut = document.querySelector('[data-zoom="-1"]');
const zoomIn = document.querySelector('[data-zoom="1"]');
const zoomLevel = document.querySelector("#segment-zoom-level");
const { profiles, bins } = JSON.parse(document.querySelector("#segment-data").textContent);
const colors = { 1: "#986406", 2: "#2f70bb", 3: "#1b6c67" };
const maxCount = Math.ceil(Math.max(...bins.map(bin => bin.customers)) / 50) * 50;
const initialAngle = -0.58;
const initialTilt = Math.asin(0.40);
const tiltLimit = 85 * Math.PI / 180;
const minZoom = 100;
const maxZoom = 250;
let angle = initialAngle;
let tilt = initialTilt;
let dragFrame = null;
let zoomPercent = minZoom;
let mode = "2d";
let selected = "all";
let drag = null;
let dragged = false;

function shape(name, attributes, content) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", name);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  if (content !== undefined) node.textContent = content;
  return node;
}

function gridLine(layer, start, end, style = "chart-grid") {
  layer.append(shape("line", {
    x1: start.x, y1: start.y, x2: end.x, y2: end.y, class: style,
  }));
}

function tick(layer, point, value, offsetX, offsetY, anchor = "middle") {
  layer.append(shape("text", {
    x: point.x + offsetX, y: point.y + offsetY, class: "chart-tick", "text-anchor": anchor,
  }, value));
}

function addBin(layer, point, bin, is3d, project, compact) {
  const color = colors[bin.Segment];
  const radius = is3d ? (compact ? 3 : 4) : 2 + (compact ? 6 : 9) * Math.sqrt(bin.customers / maxCount);
  const group = shape("g", { class: "segment-mark", "data-bin": bin.index });
  if (is3d) {
    const base = project(bin.months, bin.charge, 0);
    group.append(shape("line", {
      x1: base.x, y1: base.y, x2: point.x, y2: point.y,
      stroke: color, "stroke-opacity": 0.55, "stroke-width": 2,
    }));
  }
  group.append(shape("circle", {
    cx: point.x, cy: point.y, r: radius, fill: color, "fill-opacity": is3d ? 0.88 : 0.45,
    stroke: color, "stroke-width": 1,
  }));
  group.append(shape("circle", {
    cx: point.x, cy: point.y, r: Math.max(radius, is3d ? 7 : 5), fill: "transparent",
  }));
  layer.append(group);
}

function addCenter(layer, point, profile) {
  const color = colors[profile.Segment];
  const marker = shape("g", { class: "segment-mark", "data-center": profile.Segment });
  marker.append(shape("circle", { cx: point.x, cy: point.y, r: 10, fill: "white", stroke: color, "stroke-width": 2 }));
  marker.append(shape("path", {
    d: "M" + (point.x - 4) + " " + point.y + "h8 M" + point.x + " " + (point.y - 4) + "v8",
    stroke: color, "stroke-width": 2,
  }));
  layer.append(marker);
}

function render() {
  const { width, height } = svg.getBoundingClientRect();
  if (!width || !height) return;
  const is3d = mode === "3d";
  const grid = shape("g", {});
  const marks = shape("g", {});
  const labels = shape("g", { class: "chart-labels" });
  const right = width - 15;
  const left = 34;
  const top = 13;
  const bottom = height - 30;
  svg.setAttribute("viewBox", "0 0 " + width + " " + height);

  function flat(months, dollars) {
    return { x: left + months / 72 * (right - left), y: bottom - (dollars - 10) / 115 * (bottom - top) };
  }

  const zoom = zoomPercent / 100;
  const scale = Math.min((width - 68) / 1.6, height * 0.88) * zoom;
  const heightScale = Math.min(width * 0.69, height * 0.88) * zoom;
  const cosine = Math.cos(angle);
  const sine = Math.sin(angle);
  const tiltSine = Math.sin(tilt);
  const tiltCosine = Math.cos(tilt);
  const floorSlope = Math.sign(tiltSine) * Math.min(scale * Math.abs(tiltSine), height * 0.50 * zoom);
  const countRise = heightScale * 0.63 * tiltCosine;
  const originY = height * (0.50 + 0.15 * zoom * tiltCosine);

  function spatial(months, dollars, count) {
    const x = (months / 72 - 0.5) * 1.25;
    const y = (dollars - 10) / 115 - 0.5;
    const across = x * cosine - y * sine;
    const toward = x * sine + y * cosine;
    const z = count / maxCount;
    return {
      x: width * 0.50 + across * scale,
      y: originY + toward * floorSlope - z * countRise,
      depth: toward * tiltCosine + z * tiltSine,
    };
  }

  const project = is3d ? spatial : flat;
  const shown = bins.flatMap((bin, index) => {
    if (selected !== "all" && Number(selected) !== bin.Segment) return [];
    const point = project(bin.months, bin.charge, bin.customers);
    return [{ bin: { ...bin, index }, point }];
  });

  if (is3d) {
    const frontCharge = cosine >= 0 ? 125 : 10;
    const frontMonth = sine >= 0 ? 72 : 0;
    const corners = [project(0, 10, 0), project(72, 10, 0), project(0, 125, 0), project(72, 125, 0)];
    const origin = corners.reduce((leftmost, corner) => corner.x < leftmost.x ? corner : leftmost);
    for (const months of [0, 24, 48, 72]) {
      gridLine(grid, project(months, 10, 0), project(months, 125, 0));
      tick(labels, project(months, frontCharge, 0), months + " თვე", 0, 16);
    }
    const chargeTicks = width < 420 ? [25, 75, 125] : [25, 50, 75, 100, 125];
    for (const dollars of chargeTicks) {
      gridLine(grid, project(0, dollars, 0), project(72, dollars, 0));
      tick(labels, project(frontMonth, dollars, 0), "$" + dollars, frontMonth === 0 ? -7 : 7, 4,
        frontMonth === 0 ? "end" : "start");
    }
    const tip = { x: origin.x, y: origin.y - countRise };
    gridLine(grid, origin, tip, "chart-baseline");
    const countTicks = countRise < 56 ? [0, maxCount] : [0, maxCount / 2, maxCount];
    for (const count of countTicks) {
      const mark = { x: origin.x, y: origin.y - (count / maxCount) * countRise };
      gridLine(grid, { x: mark.x - 4, y: mark.y }, mark, "chart-baseline");
      tick(labels, mark, count, -7, 4, "end");
    }
    shown.sort((first, second) => first.point.depth - second.point.depth);
  } else {
    for (const dollars of [25, 50, 75, 100, 125]) {
      const p = flat(0, dollars);
      gridLine(grid, p, flat(72, dollars));
      tick(grid, p, dollars, -8, 4, "end");
    }
    const timeTicks = width < 420 ? [0, 24, 48, 72] : [0, 12, 24, 36, 48, 60, 72];
    for (const months of timeTicks) tick(grid, flat(months, 10), months, 0, 17);
    gridLine(grid, flat(0, 10), flat(72, 10), "chart-baseline");
  }

  for (const { bin, point } of shown) addBin(marks, point, bin, is3d, project, width < 420);
  if (!is3d) {
    for (const profile of profiles) {
      if (selected === "all" || Number(selected) === profile.Segment) {
        addCenter(marks, flat(profile.tenure, profile.MonthlyCharges), profile);
      }
    }
  }
  svg.replaceChildren(grid, marks, labels);
}

function showDetail(mark) {
  if (!mark) return;
  if (mark.dataset.center) {
    const profile = profiles.find(row => row.Segment === Number(mark.dataset.center));
    detail.textContent = "ჯგუფი " + profile.Segment + " · ცენტრი: " + profile.tenure.toFixed(1)
      + " თვე, $" + profile.MonthlyCharges.toFixed(2) + " თვეში";
  } else {
    const bin = bins[Number(mark.dataset.bin)];
    detail.textContent = "ჯგუფი " + bin.Segment + " · " + bin.customers + " აბონენტი · საშუალოდ "
      + bin.months.toFixed(1) + " თვე, $" + bin.charge.toFixed(2) + " თვეში";
  }
}

for (const button of document.querySelectorAll("[data-mode]")) {
  button.addEventListener("click", () => {
    mode = button.dataset.mode;
    const is3d = mode === "3d";
    for (const viewButton of document.querySelectorAll("[data-mode]")) {
      viewButton.setAttribute("aria-pressed", viewButton === button);
    }
    rotation.hidden = !is3d;
    svg.classList.toggle("rotatable", is3d);
    units.textContent = is3d ? "სიმაღლე · აბონენტების რაოდენობა" : "თვიური გადასახადი ($)";
    xAxis.hidden = is3d;
    guide.textContent = is3d
      ? "იატაკზე ჩანს ხანგრძლივობა და გადასახადი. ხედის შესაცვლელად გადაათრიეთ დიაგრამა მარცხნივ, მარჯვნივ, ზემოთ ან ქვემოთ, ან გამოიყენეთ ისრები."
      : "რგოლის ზომა მსგავსი პროფილის აბონენტების რაოდენობას აჩვენებს. ჯვარი ჯგუფის ცენტრია. შეეხეთ წერტილს დეტალებისთვის.";
    detail.textContent = "";
    render();
  });
}

for (const button of document.querySelectorAll("[data-segment]")) {
  button.addEventListener("click", () => {
    selected = button.dataset.segment;
    for (const filter of document.querySelectorAll("[data-segment]")) {
      filter.setAttribute("aria-pressed", filter === button);
    }
    for (const profile of document.querySelectorAll("[data-profile]")) {
      profile.classList.toggle("profile-selected", selected === profile.dataset.profile);
    }
    detail.textContent = selected === "all" ? "ნაჩვენებია სამივე ჯგუფი." : "ნაჩვენებია ჯგუფი " + selected + ".";
    render();
  });
}

function setZoom(percent) {
  zoomPercent = Math.min(maxZoom, Math.max(minZoom, percent));
  zoomLevel.textContent = zoomPercent + "%";
  zoomOut.disabled = zoomPercent === minZoom;
  zoomIn.disabled = zoomPercent === maxZoom;
  render();
}

for (const button of [zoomOut, zoomIn]) {
  button.addEventListener("click", () => setZoom(zoomPercent + 25 * Number(button.dataset.zoom)));
}

function setTilt(radians) {
  tilt = Math.min(tiltLimit, Math.max(-tiltLimit, radians));
}

for (const button of document.querySelectorAll("[data-tilt]")) {
  button.addEventListener("click", () => {
    setTilt(tilt + 0.22 * Number(button.dataset.tilt));
    render();
  });
}

for (const button of document.querySelectorAll("[data-rotate]")) {
  button.addEventListener("click", () => {
    if (button.dataset.rotate === "reset") {
      angle = initialAngle;
      setTilt(initialTilt);
      setZoom(minZoom);
    } else {
      angle += 0.27 * Number(button.dataset.rotate);
      render();
    }
  });
}

svg.addEventListener("pointerover", event => {
  if (event.pointerType === "mouse" && !drag) showDetail(event.target.closest(".segment-mark"));
});
svg.addEventListener("click", event => {
  if (!dragged) showDetail(event.target.closest(".segment-mark"));
  dragged = false;
});
svg.addEventListener("pointerdown", event => {
  if (mode === "3d" && event.isPrimary && event.button === 0) {
    dragged = false;
    drag = { id: event.pointerId, x: event.clientX, y: event.clientY, angle, tilt };
  }
});
svg.addEventListener("pointermove", event => {
  if (drag?.id !== event.pointerId) return;
  const dx = event.clientX - drag.x;
  const dy = event.clientY - drag.y;
  if (!dragged && Math.hypot(dx, dy) < 5) return;
  if (!dragged) svg.setPointerCapture(event.pointerId);
  dragged = true;
  angle = drag.angle + dx * 0.012;
  setTilt(drag.tilt - dy * 0.012);
  if (dragFrame === null) {
    dragFrame = requestAnimationFrame(() => {
      dragFrame = null;
      render();
    });
  }
});
for (const eventName of ["pointerup", "pointercancel", "lostpointercapture", "pointerleave"]) {
  svg.addEventListener(eventName, event => {
    if (drag?.id === event.pointerId && (eventName !== "pointerleave" || !svg.hasPointerCapture(event.pointerId))) {
      drag = null;
    }
  });
}

for (const element of document.querySelectorAll("[data-interactive]")) element.hidden = false;
new ResizeObserver(render).observe(svg);
render();

// Sensor nodes. x/y are positions on the 800 x 500 map.
const nodes = [
  { id: 1,  x: 200, y: 350, status: "normal",  temp: 18, battery: 3.9 },
  { id: 2,  x: 300, y: 250, status: "normal",  temp: 19, battery: 3.8 },
  { id: 3,  x: 200, y: 150, status: "cool",    temp: 13, battery: 3.9 },
  { id: 4,  x: 400, y: 400, status: "normal",  temp: 17, battery: 3.4 },
  { id: 5,  x: 500, y: 250, status: "warm",    temp: 35, battery: 3.8 },
  { id: 6,  x: 600, y: 150, status: "hot",     temp: 58, battery: 3.7 },
  { id: 7,  x: 650, y: 250, status: "hot",     temp: 55, battery: 3.8 },
  { id: 8,  x: 550, y: 400, status: "offline", temp: null, battery: null },
  { id: 9,  x: 300, y: 100, status: "cool",    temp: 12, battery: 4.0 },
  { id: 10, x: 400, y: 180, status: "normal",  temp: 20, battery: 3.9 },
  { id: 11, x: 700, y: 350, status: "warm",    temp: 32, battery: 3.9 },
  { id: 12, x: 700, y: 100, status: "warm",    temp: 34, battery: 3.8 },
  { id: 13, x: 450, y: 320, status: "normal",  temp: 21, battery: 3.9 },
  { id: 14, x: 250, y: 450, status: "normal",  temp: 16, battery: 4.0 },
  { id: 15, x: 750, y: 450, status: "normal",  temp: 18, battery: 3.9 },
];

const base = { x: 100, y: 400 };
const linkRange = 150; // nodes closer than this are linked by radio

const map = document.getElementById("map");
const tooltip = document.getElementById("tooltip");

// Draw dotted radio links between nearby nodes (and the base)
const points = [base, ...nodes];
let links = "";
points.forEach((a, i) => {
  points.slice(i + 1).forEach(b => {
    if (Math.hypot(a.x - b.x, a.y - b.y) < linkRange) {
      links += `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}"/>`;
    }
  });
});
document.getElementById("links").innerHTML = links;

// Draw the nodes and give each one a tooltip
for (const node of nodes) {
  const dot = document.createElementNS("http://www.w3.org/2000/svg", "circle");
  dot.setAttribute("cx", node.x);
  dot.setAttribute("cy", node.y);
  dot.setAttribute("r", 10);
  dot.setAttribute("class", node.status);
  dot.addEventListener("mouseenter", () => showTooltip(node));
  dot.addEventListener("mouseleave", () => (tooltip.hidden = true));
  map.appendChild(dot);
}

function showTooltip(node) {
  if (node.status === "offline") {
    tooltip.innerHTML = `<strong>Node ${node.id}</strong>Offline`;
  } else {
    tooltip.innerHTML = `
      <strong>Node ${node.id}</strong>
      Temperature ${node.temp} °C<br>
      Battery ${node.battery} V<br>
      Status ${node.status}`;
  }

  tooltip.style.left = (node.x / 800) * 100 + "%";
  tooltip.style.top = (node.y / 500) * 100 + "%";

  const dx = node.x > 600 ? "calc(-100% - 15px)" : "15px";
  const dy = node.y > 380 ? "calc(-100% - 15px)" : "15px";
  tooltip.style.transform = `translate(${dx}, ${dy})`;
  tooltip.hidden = false;
}


const online = nodes.filter(n => n.status !== "offline");
const onFire = nodes.filter(n => n.status === "hot" || n.status === "warm");

document.getElementById("online").textContent = `${online.length} of ${nodes.length} nodes online`;
document.getElementById("fire-nodes").textContent = onFire.map(n => n.id).join(", ");

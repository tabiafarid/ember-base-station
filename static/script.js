const base = { x: 100, y: 400 };
const linkRange = 150; // nodes closer than this are linked by radio

const tooltip = document.getElementById("tooltip");
let selectedNodeId = null;

function statusOf(node) {
  if (node.temp === null) return "offline";
  if (node.temp < 15) return "cool";
  if (node.temp < 30) return "normal";
  if (node.temp < 50) return "warm";
  return "hot";
}

// Draw everything from a list of nodes
function draw(nodes) {
  // Nodes that just joined have no position yet so they can't be drawn
  const placed = nodes.filter(n => n.x !== null && n.y !== null);

  // dotted radio links between nearby nodes (and the base)
  const points = [base, ...placed];
  let links = "";
  points.forEach((a, i) => {
    points.slice(i + 1).forEach(b => {
      if (Math.hypot(a.x - b.x, a.y - b.y) < linkRange) {
        links += `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}"/>`;
      }
    });
  });
  document.getElementById("links").innerHTML = links;

  // Draw the nodes and give each a tooltip
  const nodesGroup = document.getElementById("nodes");
  nodesGroup.innerHTML = ""; // remove the old dots before drawing new ones
  for (const node of placed) {
    const dot = document.createElementNS("http://www.w3.org/2000/svg", "circle");
    dot.setAttribute("cx", node.x);
    dot.setAttribute("cy", node.y);
    dot.setAttribute("r", 10);
    dot.setAttribute("class", statusOf(node));
    dot.addEventListener("mouseenter", () => showTooltip(node));
    dot.addEventListener("mouseleave", () => {
      tooltip.hidden = true});

    dot.addEventListener("click", () => {
      selectedNodeId = node.id;
      showNodeDetails(node);
    });

    nodesGroup.appendChild(dot);
  }

  const online = nodes.filter(n => statusOf(n) !== "offline");
  const onFire = nodes.filter(n => ["warm", "hot"].includes(statusOf(n)));

  document.getElementById("online").textContent = `${online.length} of ${nodes.length} nodes online`;
  const ids = onFire.map(n => n.id).join(", ");
  let message;
  if (onFire.length === 0) {
    message = "No nodes are reporting high temperatures.";
  } else if (onFire.length === 1) {
    message = `Node ${ids} is reporting high temperatures.`;
  } else {
    message = `Nodes ${ids} are reporting high temperatures.`;
  }
  document.getElementById("fire-nodes").textContent = message;

  if (selectedNodeId !== null) {
    const selectedNode = nodes.find(n => n.id === selectedNodeId);

    if (selectedNode) {
      showNodeDetails(selectedNode);
    }
  }
}

function showTooltip(node) {
  if (statusOf(node) === "offline") {
    tooltip.innerHTML = `<strong>Node ${node.id}</strong>Offline`;
  } else {
    tooltip.innerHTML = `
      <strong>Node ${node.id}</strong>
      Temperature ${node.temp} °C<br>
      Battery ${node.battery} V<br>
      Status ${statusOf(node)}`;
  }

  tooltip.style.left = (node.x / 800) * 100 + "%";
  tooltip.style.top = (node.y / 500) * 100 + "%";

  const dx = node.x > 600 ? "calc(-100% - 15px)" : "15px";
  const dy = node.y > 380 ? "calc(-100% - 15px)" : "15px";
  tooltip.style.transform = `translate(${dx}, ${dy})`;
  tooltip.hidden = false;
}

// function takes sensor's info and displays it
function showNodeDetails(node) {
  const panel = document.getElementById("node-details");

  document.getElementById("detail-id").textContent = node.id;
  document.getElementById("detail-status").textContent = statusOf(node);
  document.getElementById("detail-temp").textContent = node.temp === null ? "Offline" : `${node.temp} °C`;
  document.getElementById("detail-humidity").textContent = node.humidity === null ? "Unavailable" : `${node.humidity}`;
  document.getElementById("detail-battery").textContent = node.battery === null ? "Unavailable" : `${node.battery} V`;
  document.getElementById("detail-position").textContent = `${node.x}, ${node.y}`;

  panel.hidden = false;
}

// Ask the server for the node list and redraw
function refresh() {
  fetch("/api/state")
    .then(response => response.json())
    .then(data => draw(data.nodes));
}

refresh();                  // once right away
setInterval(refresh, 2000); // then every 2 seconds

document.getElementById("close-details").addEventListener("click", () => {
  document.getElementById("node-details").hidden = true;
  selectedNodeId = null;
});
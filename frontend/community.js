const $ = id => document.getElementById(id);
function network() {
  $("network").textContent = navigator.onLine ? "" : "Offline · Only the interface and emergency contacts are available.";
}
network();
window.addEventListener("online", network);
window.addEventListener("offline", network);

for (const id of ["domain", "category"]) $(id).oninput = () => $("publish").checked = false;
for (const action of ["lookup", "recent", "report"]) {
  $(action).onclick = async () => {
    const output = $("reports");
    const payload = {domain: $("domain").value.trim()};
    if (action === "report") {
      if (!$("publish").checked) {
        output.textContent = "Check the consent box before publishing.";
        return;
      }
      payload.category = $("category").value;
      payload.consent = true;
      $("publish").checked = false;
    }
    output.textContent = "Checking…";
    try {
      const response = await fetch("/api/community/" + action, action === "recent" ? {} : {
        method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(payload)
      });
      const data = await response.json();
      if (!response.ok) { output.textContent = data.detail; return; }
      const rows = Array.isArray(data) ? data : [data];
      output.textContent = rows[0]?.count ? "" : "No reports. Safety unknown.";
      for (const row of rows.filter(r => r.count)) {
        const item = document.createElement("p");
        item.textContent = row.domain + " · " + row.category.replaceAll("_"," ") +
          " · Reports: " + row.count + " · Unverified · " + row.last_reported + " UTC";
        output.append(item);
      }
    } catch { output.textContent = "Community service unavailable."; }
  };
}

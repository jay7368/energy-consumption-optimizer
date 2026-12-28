const statusElement = document.getElementById("server-status");

if (statusElement) {
  fetch("/health")
    .then((response) => response.json())
    .then((data) => { statusElement.textContent = data.status === "ok" ? "online" : "problem"; })
    .catch(() => { statusElement.textContent = "offline"; });
}

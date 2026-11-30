const camera = document.querySelector("#camera");
const preview = document.querySelector("#preview");
const placeholder = document.querySelector("#preview-placeholder");
const imageInput = document.querySelector("#image-input");
const startCameraButton = document.querySelector("#start-camera");
const captureButton = document.querySelector("#capture-photo");
const classifyButton = document.querySelector("#classify");
const message = document.querySelector("#message");
const historyContainer = document.querySelector("#history");
const statsContainer = document.querySelector("#stats");

const maxFileSize = 10 * 1024 * 1024;
const allowedTypes = ["image/jpeg", "image/png", "image/webp"];

let stream = null;
let selectedFile = null;
let selectedSource = "upload";
let previewUrl = null;

function showMessage(text, isError = false) {
  message.textContent = text;
  message.classList.toggle("error", isError);
}

function stopCamera() {
  if (stream) {
    stream.getTracks().forEach((track) => track.stop());
    stream = null;
  }

  camera.srcObject = null;
  camera.hidden = true;
  captureButton.disabled = true;
}

function displayFile(file, source) {
  if (!allowedTypes.includes(file.type)) {
    showMessage("Please choose a JPG, PNG, or WebP image.", true);
    return;
  }

  if (file.size > maxFileSize) {
    showMessage("Please choose an image smaller than 10 MB.", true);
    return;
  }

  stopCamera();

  if (previewUrl) {
    URL.revokeObjectURL(previewUrl);
  }

  selectedFile = file;
  selectedSource = source;
  previewUrl = URL.createObjectURL(file);
  preview.src = previewUrl;
  preview.hidden = false;
  placeholder.hidden = true;
  classifyButton.disabled = false;
  showMessage("Image ready to classify.");
}

startCameraButton.addEventListener("click", async () => {
  if (!navigator.mediaDevices?.getUserMedia) {
    showMessage("Camera access is unavailable. You can upload an image instead.", true);
    return;
  }

  stopCamera();

  try {
    stream = await navigator.mediaDevices.getUserMedia({ video: true });
    camera.srcObject = stream;
    camera.hidden = false;
    preview.hidden = true;
    placeholder.hidden = true;
    captureButton.disabled = false;
    showMessage("Camera ready. Take a photo when you’re ready.");
  } catch (error) {
    showMessage("Could not access your camera. You can upload an image instead.", true);
  }
});

captureButton.addEventListener("click", () => {
  if (!camera.videoWidth || !camera.videoHeight) {
    showMessage("The camera is still starting. Please try again.", true);
    return;
  }

  const canvas = document.createElement("canvas");
  canvas.width = camera.videoWidth;
  canvas.height = camera.videoHeight;
  canvas.getContext("2d").drawImage(camera, 0, 0);

  canvas.toBlob(
    (blob) => {
      if (!blob) {
        showMessage("Could not capture a photo. Please try again.", true);
        return;
      }

      const file = new File([blob], "webcam.jpg", { type: "image/jpeg" });
      displayFile(file, "webcam");
    },
    "image/jpeg",
    0.9
  );
});

imageInput.addEventListener("change", (event) => {
  const file = event.target.files[0];

  if (file) {
    displayFile(file, "upload");
  }

  // Allow the same file to be selected again.
  imageInput.value = "";
});

async function readResponse(response) {
  let data;

  try {
    data = await response.json();
  } catch (error) {
    throw new Error("The server returned an unexpected response.");
  }

  if (!response.ok) {
    throw new Error(data.error || "Something went wrong. Please try again.");
  }

  return data;
}

function displayResult(result) {
  const confidence = Number(result.confidence);

  if (!result.label || !Number.isFinite(confidence)) {
    throw new Error("The prediction response was incomplete.");
  }

  const percentage = Math.round(Math.max(0, Math.min(1, confidence)) * 100);
  document.querySelector("#result-label").textContent = result.label;
  document.querySelector("#result-confidence").textContent = `${percentage}%`;
  document.querySelector("#confidence-fill").style.width = `${percentage}%`;
  document.querySelector("#result-empty").hidden = true;
  document.querySelector("#result-content").hidden = false;
}

classifyButton.addEventListener("click", async () => {
  if (!selectedFile) return;

  classifyButton.disabled = true;
  classifyButton.textContent = "Classifying…";
  showMessage("Analyzing your image. This may take a moment.");

  try {
    const formData = new FormData();
    formData.append("image", selectedFile);
    formData.append("source", selectedSource);

    const response = await fetch("/api/classify", {
      method: "POST",
      body: formData,
    });

    const result = await readResponse(response);
    displayResult(result);
    showMessage("Classification complete.");
    await refreshDashboard();
  } catch (error) {
    showMessage(error.message || "Could not classify the image.", true);
  } finally {
    classifyButton.disabled = false;
    classifyButton.textContent = "Classify image ↗";
  }
});

function formatDate(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Date unavailable" : date.toLocaleString();
}

function renderHistory(rows) {
  historyContainer.replaceChildren();

  if (!Array.isArray(rows)) {
    throw new Error("Unexpected history response.");
  }

  if (rows.length === 0) {
    historyContainer.textContent = "No detections yet. Try classifying an image.";
    return;
  }

  rows.forEach((item) => {
    const row = document.createElement("div");
    row.className = "list-row";

    const details = document.createElement("div");
    const label = document.createElement("strong");
    const date = document.createElement("small");
    const confidence = document.createElement("span");

    label.textContent = item.label || "Unknown";
    date.textContent = formatDate(item.timestamp || item.predicted_at);
    confidence.className = "list-confidence";

    const value = Number(item.confidence);
    confidence.textContent = Number.isFinite(value)
      ? `${Math.round(value * 100)}%`
      : "—";

    details.append(label, date);
    row.append(details, confidence);
    historyContainer.append(row);
  });
}

function renderStats(rows) {
  statsContainer.replaceChildren();

  if (!Array.isArray(rows)) {
    throw new Error("Unexpected statistics response.");
  }

  if (rows.length === 0) {
    statsContainer.textContent = "Statistics will appear after your first detection.";
    return;
  }

  const maxCount = Math.max(...rows.map((item) => Number(item.count) || 0), 1);

  rows.forEach((item) => {
    const count = Math.max(0, Number(item.count) || 0);
    const row = document.createElement("div");
    const heading = document.createElement("div");
    const label = document.createElement("strong");
    const total = document.createElement("span");
    const track = document.createElement("div");
    const fill = document.createElement("div");

    row.className = "stat-row";
    heading.className = "stat-heading";
    track.className = "stat-track";
    fill.className = "stat-fill";
    label.textContent = item.label || "Unknown";
    total.textContent = count;
    fill.style.width = `${(count / maxCount) * 100}%`;

    heading.append(label, total);
    track.append(fill);
    row.append(heading, track);
    statsContainer.append(row);
  });
}

async function loadSection(url, container, render) {
  try {
    const response = await fetch(url);
    const data = await readResponse(response);
    render(data);
  } catch (error) {
    container.textContent = `Unable to load data: ${error.message}`;
  }
}

async function refreshDashboard() {
  await Promise.all([
    loadSection("/api/history", historyContainer, renderHistory),
    loadSection("/api/stats", statsContainer, renderStats),
  ]);
}

document.querySelector("#refresh").addEventListener("click", refreshDashboard);
window.addEventListener("pagehide", () => {
  stopCamera();
  if (previewUrl) URL.revokeObjectURL(previewUrl);
});

refreshDashboard();
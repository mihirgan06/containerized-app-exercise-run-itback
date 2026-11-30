# SnapSense

[![Web application](https://github.com/mihirgan06/containerized-app-exercise-run-itback/actions/workflows/web-app.yml/badge.svg?branch=main&event=push)](https://github.com/mihirgan06/containerized-app-exercise-run-itback/actions/workflows/web-app.yml?query=branch%3Amain)
[![ML client](https://github.com/mihirgan06/containerized-app-exercise-run-itback/actions/workflows/ml-client.yml/badge.svg?branch=main&event=push)](https://github.com/mihirgan06/containerized-app-exercise-run-itback/actions/workflows/ml-client.yml?query=branch%3Amain)

SnapSense is a simple webcam and image-upload dashboard. It sends an image to a pretrained MobileNet model, shows the label and confidence, and records completed detections in MongoDB.

## Team

- [Mihir Ganesan](https://github.com/mihirgan06)
- [Linh Tran](https://github.com/katiettran)
- [Brian Dai](https://github.com/BrianDai22)
- [Yash Pandya](https://github.com/yash-pandya9798)
- [Theo Goldstine](https://github.com/theoegoldstine)


## Architecture

`Browser → Flask web-app → Flask ml-client → MongoDB`

- `web-app` serves the dashboard, accepts images, records capture metadata, and reads history/statistics.
- `machine-learning-client` runs pretrained MobileNetV3 Small inference and saves predictions.
- MongoDB stores `captures` and `predictions`, linked by `capture_id`.

## Start the app

You need Docker Desktop. A webcam is optional because you can also upload an
image.

1. Open a terminal in this project folder.
2. Start the app:

   ```bash
   docker compose up --build
   ```

3. Open <http://localhost:5000> in your browser.
4. Choose **Start camera** and allow camera access, or choose **Upload image**.
5. Click **Classify image** to see the result.

To stop the app, press `Control + C` in the terminal, then run:

```bash
docker compose down
```

## Settings

You do not need to change any settings for normal local use. Docker uses these
safe local defaults:

```text
MONGO_URI=mongodb://mongodb:27017
ML_URL=http://ml-client:5001
```

`env.example` records the same defaults. The first prediction downloads the
image model, so it may take a little longer.

## Fresh-clone check

Verified on November 30, 2026 with a new local clone of the repository. The
source cloned successfully and had no uncommitted tracked files. Starting the
application could not be tested on that machine because the Docker command was
not installed. Install and start Docker Desktop, then run `docker compose up --build`
from the cloned repository to complete the check.

## API

| Endpoint | Description |
| --- | --- |
| `GET /` | Dashboard |
| `POST /api/classify` | Multipart `image` plus optional `source` |
| `GET /api/history` | Recent completed predictions |
| `GET /api/stats` | Label frequency statistics |
| `GET /health` | Web health check |
| `POST http://ml-client:5001/predict` | Internal ML endpoint; `image` and `capture_id` |
| `GET http://ml-client:5001/health` | ML health check |

JPEG, PNG, and WebP images up to 10 MB are accepted. Webcam access works on `localhost`.

## Run the tests

Use Python 3.10. From the project folder, create and activate a virtual
environment once:

```bash
python3.10 -m venv .venv
source .venv/bin/activate
```

Then run the web-app tests:

```bash
cd web-app
python -m pip install -r requirements.txt -r requirements-dev.txt
PYTHONPATH=. python -m pytest tests
```

Then run the ML-client tests:

```bash
cd ../machine-learning-client
python -m pip install -r requirements.txt -r requirements-dev.txt
PYTHONPATH=. python -m pytest tests
```

The tests use a pretend model, so you do not need to download model weights to
run them.

## If something does not work

- If the app does not open, run `docker compose ps` to see whether the services started.
- If the first image takes a while, wait a minute and try again. The model may still be downloading.
- If the camera does not work, allow camera permission in the browser or upload an image instead.
- If port 5000 is busy, close the other app using it and start SnapSense again.

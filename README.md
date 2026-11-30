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

## Run

Prerequisites: Docker Desktop and a webcam-enabled browser.

```bash
docker compose up --build
```

Open <http://localhost:5000>. Choose **Start camera** and allow browser camera access, or choose **Upload image**. Select an image and click **Classify image**. Stop with `docker compose down`; add `-v` to also remove stored database data.

The provided Compose configuration uses:

```text
MONGO_URI=mongodb://mongodb:27017
ML_URL=http://ml-client:5001
```

`env.example` records the same safe defaults. The first prediction downloads ImageNet model weights and can take longer than later predictions.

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

## Tests and checks

```bash
cd web-app
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m black --check .
python -m pylint app.py database.py
python -m pytest --cov=app --cov=database --cov-report=term-missing --cov-fail-under=80
```

For the ML client, run the same commands from `machine-learning-client` with `classifier.py` added to Pylint and `--cov=classifier` added to pytest. ML API tests mock inference. Submit a real image through Compose to verify MobileNet inference.

## Troubleshooting

- Use `docker compose ps` and `docker compose logs` if a service is unavailable.
- Wait for the first model download, then retry if the first classification is slow.
- Allow camera permission in the browser, or upload an image instead.
- Free port 5000 or change its mapping in `docker-compose.yml` if it is already in use.

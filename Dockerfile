FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 DISPLAY=:99
RUN apt-get update && apt-get install -y --no-install-recommends \
    xvfb x11vnc libgl1 libmtdev1 libx11-6 libxext6 libxrender1 libxrandr2 libxinerama1 libxcursor1 \
    libgstreamer1.0-0 gstreamer1.0-plugins-base libsm6 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["sh", "-c", "Xvfb :99 -screen 0 800x800x24 & sleep 2; x11vnc -display :99 -forever -shared -nopw -rfbport 5900 & python main.py"]

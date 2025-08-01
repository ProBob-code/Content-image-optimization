# Optimized for NVIDIA RTX 3090 with Driver 535.230.02 and CUDA 12.2
FROM nvidia/cuda:12.2.2-devel-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /opt/api

# Install system dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        software-properties-common git wget build-essential yasm nasm cmake autoconf automake libtool pkg-config \
        nano openssh-server screen unzip curl bc jq ca-certificates \
        libx264-dev libx265-dev libvpx-dev libmp3lame-dev \
        libopus-dev libass-dev libfreetype6-dev libtheora-dev libvorbis-dev \
        libssl-dev apt-utils libfdk-aac-dev \
        libdrm-dev libva-dev libvdpau-dev && \
    mkdir -p /var/run/sshd && \
    apt-get clean && rm -rf /var/lib/apt/lists/*



# Build NVENC headers from source (latest stable)
WORKDIR /opt
RUN git clone https://git.videolan.org/git/ffmpeg/nv-codec-headers.git && \
    cd nv-codec-headers && \
    git checkout n12.1.14.0 && \
    make && make install && \
    cd .. && rm -rf nv-codec-headers && \
    ldconfig

# Install Python 3.12 and create virtual environment
RUN add-apt-repository ppa:deadsnakes/ppa -y && \
    apt-get update && \
    apt-get install -y python3.12 python3.12-dev python3.12-venv && \
    curl -sS https://bootstrap.pypa.io/get-pip.py | python3.12 && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

# Create virtualenv and install yt-dlp
RUN python3.12 -m venv /opt/venv && \
    /opt/venv/bin/pip install --no-cache-dir yt-dlp

# Build FFmpeg with optimized GPU support for RTX 3090
WORKDIR /opt
RUN git clone https://github.com/FFmpeg/FFmpeg.git /opt/ffmpeg && \
    cd /opt/ffmpeg && \
    git checkout release/7.0 && \
    ./configure \
        --prefix=/usr/local/ffmpeg \
        --enable-cuda-nvcc \
        --enable-cuvid \
        --enable-nvenc \
        --enable-libnpp \
        --nvccflags="-gencode arch=compute_86,code=sm_86" \
        --extra-cflags="-I/usr/local/cuda/include" \
        --extra-ldflags="-L/usr/local/cuda/lib64 -L/usr/local/cuda/lib64/stubs -L/usr/lib/x86_64-linux-gnu" \
        --extra-libs="-lpthread -lm" \
        --enable-gpl \
        --enable-libx264 \
        --enable-libx265 \
        --enable-libvpx \
        --enable-libopus \
        --enable-libmp3lame \
        --enable-libfdk-aac \
        --enable-nonfree \
        --enable-libass \
        --enable-libfreetype \
        --enable-shared \
        --disable-static \
        --disable-debug \
        --enable-optimizations && \
    make -j$(nproc) && \
    make install && \
    ldconfig && \
    rm -rf /opt/ffmpeg && \
    echo "/usr/local/ffmpeg/lib" | tee /etc/ld.so.conf.d/ffmpeg.conf && \
    ldconfig

# Symlink FFmpeg binaries for easy access
RUN ln -s /usr/local/ffmpeg/bin/ffmpeg /usr/local/bin/ffmpeg && \
    ln -s /usr/local/ffmpeg/bin/ffprobe /usr/local/bin/ffprobe && \
    ln -s /usr/local/ffmpeg/bin/ffplay /usr/local/bin/ffplay

# Set WORKDIR back to /opt/api for application files
WORKDIR /opt/api

# Copy requirements and install Python dependencies
COPY requirements.txt /opt/api/
RUN /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY api/main.py /opt/api/
COPY . /opt/api

# Set environment variables optimized for RTX 3090
ENV PATH="/usr/local/cuda/bin:/usr/local/ffmpeg/bin:/opt/venv/bin:${PATH}" \
    LD_LIBRARY_PATH="/usr/local/cuda/lib64:/usr/local/cuda/lib64/stubs:/usr/local/ffmpeg/lib:/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH}" \
    PYTHONPATH="/opt/api" \
    NVIDIA_VISIBLE_DEVICES=all \
    NVIDIA_DRIVER_CAPABILITIES=compute,video,utility \
    CUDA_CACHE_PATH=/tmp/.nv

# Create runtime directories
RUN mkdir -p /tmp/.nv && chmod 777 /tmp/.nv

# Expose ports
EXPOSE 22 1001

# Health check to verify NVENC support is available
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD ffmpeg -f lavfi -i testsrc=duration=1:size=320x240:rate=1 -c:v h264_nvenc -f null - -v error || exit 1

# Start services
# CMD ["/bin/bash", "-c", "export LD_LIBRARY_PATH=\"/usr/local/cuda/lib64:/usr/local/cuda/lib64/stubs:/usr/local/ffmpeg/lib:/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH\" && service ssh start && ulimit -c 0 && /opt/venv/bin/gunicorn clip_process:app -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:7001 --timeout 3000"]
CMD ["/bin/bash", "-c", "export LD_LIBRARY_PATH=\"/usr/local/cuda/lib64:/usr/local/cuda/lib64/stubs:/usr/local/ffmpeg/lib:/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH\" && service ssh start && ulimit -c 0 && /opt/venv/bin/gunicorn app:app -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:7001 --timeout 3000"]
FROM python:3.11-slim

WORKDIR /app

# HF cache'i yazılabilir bir yere al (Space'te /app yazılabilir)
ENV HF_HOME=/app/.cache/huggingface

COPY requirements.txt .
# Önce torch'un CPU sürümünü kur (dev CUDA wheel'i inmesin); sonra kalan bağımlılıklar
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir -r requirements.txt

COPY . .

# HF Spaces Docker SDK uygulamayı 7860 portunda bekler
EXPOSE 7860
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860"]

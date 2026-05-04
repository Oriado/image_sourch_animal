FROM python:3.10 as build
WORKDIR /build
COPY Pipfile /build/
RUN pip install --no-cache-dir pandas click "numpy<2.0" elasticsearch[async]==7.13.4 sanic torch==1.13.1 torchvision==0.14.1 ftfy regex tqdm
RUN pip install --no-cache-dir git+https://github.com/openai/CLIP.git

FROM alpine AS get_model
ARG MODEL_URL="https://openaipublic.azureedge.net/clip/models/40d365715913c9da98579312b702a82c18be219cc2a73407c4526f58eba950af/ViT-B-32.pt"
RUN wget ${MODEL_URL} -O model.pt

FROM python:3.10-slim as application
ENV CLIP_MODEL_NAME=/model.pt
COPY --from=get_model model.pt ${CLIP_MODEL_NAME}
WORKDIR /app
COPY --from=build /usr/local/lib/python3.10/site-packages /usr/local/lib/python3.10/site-packages
COPY ./api/ /app/api/
EXPOSE 80
CMD ["python", "-m", "sanic", "api.server.app", "--port=80", "--host=0.0.0.0"]
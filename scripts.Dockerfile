FROM python:3.10 as build
WORKDIR /build
COPY Pipfile /build/
RUN pip install --no-cache-dir pandas click "numpy<2.0" elasticsearch[async]==7.13.4 sanic torch==1.13.1 torchvision==0.14.1 ftfy regex tqdm
RUN pip install --no-cache-dir git+https://github.com/openai/CLIP.git

FROM python:3.10-slim as application
WORKDIR /app
COPY --from=build /usr/local/lib/python3.10/site-packages /usr/local/lib/python3.10/site-packages
COPY ./scripts/ /app/scripts/
EXPOSE 80
ENTRYPOINT ["python", "-m", "scripts.commands"]
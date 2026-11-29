FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN useradd --create-home --uid 10001 researcher
WORKDIR /app
COPY --chown=researcher:researcher . /app
USER researcher
ENTRYPOINT ["python","-m","agent"]
CMD ["verify"]

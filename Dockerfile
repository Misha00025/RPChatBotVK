FROM python:3.11

LABEL maintainer="Misha00025<misha00025@mail.ru>"

ENV TZ=Europe/Moscow
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone
WORKDIR /app

COPY ./req.txt ./req.txt
RUN pip install -r req.txt

COPY app/ ./app/
COPY config.py vk.py version default_config.json start.sh ./

CMD ["sh", "start.sh", "vk"]

FROM python:3.9

WORKDIR /usr/src/app

COPY requirements.txt .
RUN pip install --index https://pypi.mirrors.ustc.edu.cn/simple/ --no-cache-dir -r requirements.txt

COPY . .


CMD ["python", "./main.py"]
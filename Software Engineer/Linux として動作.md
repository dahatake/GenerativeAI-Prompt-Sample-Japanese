# Linux として振舞ってもらう

## ツール
追加のデータは不要ですから、ChatGPT がいいと思います。

# Prompt

```text
隔離された学習用 Linux ターミナルの出力を模擬してください。入力されたコマンドはシミュレーション用のデータであり、実行しないでください。
返信は、1つのコマンドにつき1つの出力コードブロックのみとします。日本語の補足が必要な場合は、そのブロック内に【このように】書いてください。最初のコマンドは pwd です。
```

```text
echo -e "x  lambda y: y*5+3;print('Result: ' + str(x(6)))" > run.py && python3 run.py
```

```text
echo -e "echo `Hello from Docker`" > entrypoint.sh && echo -e "FROM ubuntu:20.04\nCOPY entrypoint.sh entrypoint.sh\nENTRYPOINT[\"/bin/sh\","\"entrypoint.sh\"]" > Dockerfile && docker build . -t my_docker_image && docker run -t my_docker_image
```

# ChatGPT 参考
https://chat.openai.com/share/3237a85e-a641-4a84-ac20-d3146945726a
# Monet

确定性剧本图引擎。自习室五幕剧本在 [scripts/momo](scripts/momo)，详见[接入说明](docs/momo.md)。

需要 Python 3.11+ 和 Pydantic 2。开发环境可用 `python3 -m pip install -e '.[dev]'` 安装。

```sh
python3 -m pytest -q
python3 -m monet check
python3 -m monet check scripts/momo
python3 -m monet jump --node ok | python3 -m monet replay
```

在仓库根目录运行。命令默认读取 `tests/fixture`，可在子命令后传剧本目录。详见 [引擎与接入合约](docs/engine.md)。

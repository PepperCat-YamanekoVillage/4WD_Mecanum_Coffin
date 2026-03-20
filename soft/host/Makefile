setup:
	python3 -m venv .venv && \
	source .venv/bin/activate && \
	pip install pyserial

device:
	platformio device list

run:
	source .venv/bin/activate && python main.py /dev/cu.usbmodem1101

clean:
	rm -rf .venv

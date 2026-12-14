.PHONY: build push

IMAGE := ghcr.io/misha00025/rpchatbot

build:
	docker build -t $(IMAGE):latest $(if $(filter-out latest,$(VERSION)),-t $(IMAGE):$(VERSION)) .

push:
	$(if $(filter-out latest,$(VERSION)),docker push $(IMAGE):$(VERSION) && )docker push $(IMAGE):latest

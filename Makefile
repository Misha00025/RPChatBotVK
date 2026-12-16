.PHONY: build buildx push

IMAGE := ghcr.io/misha00025/rpchatbot
PLATFORMS := linux/amd64,linux/arm64

build:
	docker build -t $(IMAGE):latest $(if $(filter-out latest,$(VERSION)),-t $(IMAGE):$(VERSION)) .

buildx:
	docker buildx build --platform ${PLATFORMS} -t $(IMAGE):latest $(if $(filter-out latest,$(VERSION)),-t $(IMAGE):$(VERSION)) --load --provenance=false .

push:
	$(if $(filter-out latest,$(VERSION)),docker push $(IMAGE):$(VERSION) && )docker push $(IMAGE):latest


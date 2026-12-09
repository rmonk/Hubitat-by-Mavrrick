.PHONY: all build clean bundle-govee-v2 fork-bundle fork-manifest sync sync-all sync-list

BUILD_DIR := build
GOVEE_V2_DIR := Govee/v2
GOVEE_BUNDLE_DIR := Govee/bundle

all: build

build: bundle-govee-v2

sync:
	python3 scripts/hubitat_sync.py push Govee/v2/Mavrrick.Goveev2ColorLights3Driver.groovy Govee/v2/Mavrrick.GoveeIntegrationv2.groovy

sync-all:
	python3 scripts/hubitat_sync.py push-all

sync-list:
	python3 scripts/hubitat_sync.py list

bundle-govee-v2:
	@mkdir -p $(BUILD_DIR)/govee-v2-bundle
	@cp $(GOVEE_V2_DIR)/Mavrrick.Govee_Cloud_RGB.groovy $(BUILD_DIR)/govee-v2-bundle/
	@cp $(GOVEE_V2_DIR)/Mavrrick.Govee_Cloud_API.groovy $(BUILD_DIR)/govee-v2-bundle/
	@cp $(GOVEE_V2_DIR)/Mavrrick.Govee_Cloud_Level.groovy $(BUILD_DIR)/govee-v2-bundle/
	@cp $(GOVEE_V2_DIR)/Mavrrick.Govee_Cloud_MQTT.groovy $(BUILD_DIR)/govee-v2-bundle/
	@cp $(GOVEE_V2_DIR)/Mavrrick.Govee_LAN_API.groovy $(BUILD_DIR)/govee-v2-bundle/
	@cp $(GOVEE_V2_DIR)/Mavrrick.Govee_Cloud_Life.groovy $(BUILD_DIR)/govee-v2-bundle/
	@cp $(GOVEE_BUNDLE_DIR)/install.txt $(BUILD_DIR)/govee-v2-bundle/
	@cp $(GOVEE_BUNDLE_DIR)/update.txt $(BUILD_DIR)/govee-v2-bundle/
	@rm -f $(BUILD_DIR)/Govee_Integration_v2.zip
	@cd $(BUILD_DIR)/govee-v2-bundle && zip -q -r ../Govee_Integration_v2.zip .
	@echo "Built $(BUILD_DIR)/Govee_Integration_v2.zip"

# Fork distribution for Hubitat Package Manager: builds the bundle zip from this
# branch and a manifest pointing at it. Kept separate from upstream's files so
# rebases stay conflict-free. Run after each rebase, then commit both outputs.
fork-bundle: bundle-govee-v2
	@cp $(BUILD_DIR)/Govee_Integration_v2.zip $(GOVEE_BUNDLE_DIR)/Govee_Integration_v2-fork.zip
	@echo "Updated $(GOVEE_BUNDLE_DIR)/Govee_Integration_v2-fork.zip"

# Version suffix (2.3.1 -> 2.3.1.N) so HPM sees fork updates:
#   make fork-manifest                  reuse the current suffix
#   make fork-manifest BUMP=1           increment it (do this when publishing changes)
#   make fork-manifest FORK_VERSION=N   set it explicitly
fork-manifest: fork-bundle
	python3 scripts/make_fork_manifest.py $(if $(FORK_VERSION),--fork-version $(FORK_VERSION)) $(if $(BUMP),--bump)

clean:
	@rm -rf $(BUILD_DIR)

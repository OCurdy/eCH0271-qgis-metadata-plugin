#/***************************************************************************
# eCH0271
#
# Plugin to create and export geometadata in eCH0271
#							 -------------------
#		begin				: 2026-11-30
#		git sha				: $Format:%H$
#		copyright			: (C) 2026 by swisstopo
#		email				: geocat@swisstopo.ch
# ***************************************************************************/
#
#/***************************************************************************
# *																		 *
# *   This program is free software; you can redistribute it and/or modify  *
# *   it under the terms of the GNU General Public License as published by  *
# *   the Free Software Foundation; either version 2 of the License, or	 *
# *   (at your option) any later version.								   *
# *																		 *
# ***************************************************************************/

#################################################
# Edit the following to match your sources lists
#################################################


#Add iso code for any locales you want to support here (space separated)
# default is no locales
# LOCALES = af
LOCALES =

# If locales are enabled, set the name of the lrelease binary on your system. If
# you have trouble compiling the translations, you may have to specify the full path to
# lrelease
#LRELEASE = lrelease
#LRELEASE = lrelease-qt4


# translation
SOURCES = \
	__init__.py \
	eCH_0271_plugin.py eCH_0271_plugin_dialog.py

PLUGINNAME = eCH_0271_plugin

PY_FILES = \
	__init__.py \
	eCH_0271_plugin.py eCH_0271_plugin_dialog.py

UI_FILES = eCH_0271_plugin_dialog_base.ui

EXTRAS = metadata.txt icon.png

EXTRA_DIRS =

PEP8EXCLUDE=pydev,conf.py,third_party,ui

# QGISDIR is the absolute path to your QGIS Python plugins directory.
# It is set automatically based on your OS and QGIS version:
#	* Linux QGIS3:   ~/.local/share/QGIS/QGIS3/profiles/default/python/plugins
#	* Linux QGIS4:   ~/.local/share/QGIS/QGIS4/profiles/default/python/plugins
#	* Mac OS X QGIS3: ~/Library/Application Support/QGIS/QGIS3/profiles/default/python/plugins
#	* Mac OS X QGIS4: ~/Library/Application Support/QGIS/QGIS4/profiles/default/python/plugins
#	* Windows QGIS3: %APPDATA%\QGIS\QGIS3\profiles\default\python\plugins
#	* Windows QGIS4: %APPDATA%\QGIS\QGIS4\profiles\default\python\plugins

QGISDIR=H:AppData/Roaming/QGIS/QGIS3/profiles/default/python/plugins

#################################################
# Normally you would not need to edit below here
#################################################

HELP = help/build/html

PLUGIN_UPLOAD = $(c)/scripts/plugin_upload.py

.PHONY: default
default:
	@echo While you can use make to build and deploy your plugin, pb_tool
	@echo is a much better solution.
	@echo A Python script, pb_tool provides platform independent management of
	@echo your plugins and runs anywhere.
	@echo You can install pb_tool using: pip install pb_tool
	@echo See https://g-sherman.github.io/plugin_build_tool/ for info. 

%.qm : %.ts
	$(LRELEASE) $<

test: transcompile
	@echo
	@echo "----------------------"
	@echo "Regression Test Suite"
	@echo "----------------------"

	@# Preceding dash means that make will continue in case of errors
	@-export PYTHONPATH=`pwd`:$(PYTHONPATH); \
		export QGIS_DEBUG=0; \
		export QGIS_LOG_FILE=/dev/null; \
		nosetests -v --with-id --with-coverage --cover-package=. \
		3>&1 1>&2 2>&3 3>&- || true
	@echo "----------------------"
	@echo "If you get a 'no module named qgis.core' error, make sure"
	@echo "you have QGIS installed and your environment is properly configured."
	@echo "Or use the Docker development environment: make docker-dev"
	@echo "----------------------"

deploy: transcompile doc
	@echo
	@echo "------------------------------------------"
	@echo "Deploying plugin to your QGIS plugins directory."
	@echo "------------------------------------------"
	mkdir -p $(QGISDIR)/$(PLUGINNAME)
	cp -vf $(PY_FILES) $(QGISDIR)/$(PLUGINNAME)
	$(if $(UI_FILES), cp -vf $(UI_FILES) $(QGISDIR)/$(PLUGINNAME))
	cp -vf $(EXTRAS) $(QGISDIR)/$(PLUGINNAME)
	cp -vfr i18n $$(HOME)/$$(QGISDIR)/python/plugins/$$(PLUGINNAME)
	cp -vfr $$(HELP) $$(HOME)/$$(QGISDIR)/python/plugins/$$(PLUGINNAME)/help
	# Copy extra directories if any
	$(if $(EXTRA_DIRS), $(foreach EXTRA_DIR,$(EXTRA_DIRS), cp -R $(EXTRA_DIR) $(QGISDIR)/$(PLUGINNAME)/;))


# The dclean target removes compiled python files from plugin directory
# also deletes any .git entry
dclean:
	@echo
	@echo "-----------------------------------"
	@echo "Removing any compiled python files."
	@echo "-----------------------------------"
	find $(QGISDIR)/$(PLUGINNAME) -iname "*.pyc" -delete
	find $(QGISDIR)/$(PLUGINNAME) -iname ".git" -prune -exec rm -Rf {} \;


derase:
	@echo
	@echo "-------------------------"
	@echo "Removing deployed plugin."
	@echo "-------------------------"
	rm -Rf $(QGISDIR)/$(PLUGINNAME)

zip: deploy dclean
	@echo
	@echo "---------------------------"
	@echo "Creating plugin zip bundle."
	@echo "---------------------------"
	# The zip target deploys the plugin and creates a zip file with the deployed
	# content. You can then upload the zip file on http://plugins.qgis.org
	rm -f $(PLUGINNAME).zip
	cd $(QGISDIR); zip -9r $(CURDIR)/$(PLUGINNAME).zip $(PLUGINNAME)

package:
	# Create a zip package of the plugin named $(PLUGINNAME).zip.
	# This requires use of git (your plugin development directory must be a
	# git repository).
	# To use, pass a valid commit or tag as follows:
	#   make package VERSION=Version_0.3.2
ifeq ($(VERSION),)
	@echo "ERROR: No VERSION specified. Usage: make package VERSION=Version_0.3.2"
else
	@echo
	@echo "------------------------------------"
	@echo "Exporting plugin to zip package.	"
	@echo "------------------------------------"
	rm -f $(PLUGINNAME).zip
	git archive --prefix=$(PLUGINNAME)/ -o $(PLUGINNAME).zip $(VERSION)
	echo "Created package: $(PLUGINNAME).zip"
endif

upload: zip
	@echo
	@echo "-------------------------------------"
	@echo "Uploading plugin to QGIS Plugin repo."
	@echo "-------------------------------------"
	$(PLUGIN_UPLOAD) $(PLUGINNAME).zip

transup:
	@echo
	@echo "------------------------------------------------"
	@echo "Updating translation files with any new strings."
	@echo "------------------------------------------------"
	@chmod +x scripts/update-strings.sh
	@scripts/update-strings.sh $(LOCALES)

transcompile:
	@echo
	@echo "----------------------------------------"
	@echo "Compiled translation files to .qm files."
	@echo "----------------------------------------"
	@chmod +x scripts/compile-strings.sh
	@scripts/compile-strings.sh $(LRELEASE) $(LOCALES)

transclean:
	@echo
	@echo "------------------------------------"
	@echo "Removing compiled translation files."
	@echo "------------------------------------"
	rm -f i18n/*.qm

clean:
	@echo
	@echo "----------------------------------"
	@echo "Removing uic generated files"
	@echo "----------------------------------"
	rm $(COMPILED_UI_FILES)

doc:
	@echo
	@echo "------------------------------------"
	@echo "Building documentation using sphinx."
	@echo "------------------------------------"
	cd help; make html

pylint:
	@echo
	@echo "-----------------"
	@echo "Pylint violations"
	@echo "-----------------"
	@pylint --reports=n --rcfile=pylintrc . || true
	@echo
	@echo "----------------------"
	@echo "If you get a 'no module named qgis.core' error, make sure"
	@echo "you have QGIS installed and your environment is properly configured."
	@echo "Or use the Docker development environment: make docker-dev"
	@echo "----------------------"


# Run pep8 style checking
#http://pypi.python.org/pypi/pep8
pep8:
	@echo
	@echo "-----------"
	@echo "PEP8 issues"
	@echo "-----------"
	@pep8 --repeat --ignore=E203,E121,E122,E123,E124,E125,E126,E127,E128 --exclude $(PEP8EXCLUDE) . || true
	@echo "-----------"
	@echo "Ignored in PEP8 check:"
	@echo $(PEP8EXCLUDE)

# ========================================
# Docker development targets
# ========================================

QGIS_VERSION ?= 3.44.0
QGIS_DATA_DIR ?= $(HOME)/qgis_dev_data
PLUGIN_VOLUME_NAME ?= ech0271_qgis_metadata_plugin

.PHONY: docker-dev
docker-dev:
	@echo
	@echo "Starting QGIS development container with live plugin mounting..."
	@echo
	@mkdir -p $(QGIS_DATA_DIR)
	@echo "🔐 Ensuring X11 access from Docker..."
	@xhost +local:docker 2>/dev/null || true
	@echo "✓ X11 access configured"
	@echo
	@docker run --rm -it --name qgis_$(PLUGINNAME) \
		-v /tmp/.X11-unix:/tmp/.X11-unix:rw \
		-v $(HOME)/.Xauthority:$(HOME)/.Xauthority:rw \
		-v $(QGIS_DATA_DIR):/root/.local/share/QGIS \
		-v $(CURDIR):/root/.local/share/QGIS/QGIS3/profiles/default/python/plugins/$(PLUGIN_VOLUME_NAME) \
		-e DISPLAY=$(DISPLAY) \
		-e QT_X11_NO_MITSHM=1 \
		-e LIBGL_ALWAYS_SOFTWARE=1 \
		-e LANG=C.UTF-8 \
		-e LC_ALL=C.UTF-8 \
		-e QT_QPA_PLATFORM=xcb \
		qgis/qgis:$(QGIS_VERSION) qgis

.PHONY: docker-bash
docker-bash:
	@echo
	@echo "Starting QGIS development container with bash..."
	@echo
	@mkdir -p $(QGIS_DATA_DIR)
	@echo "🔐 Ensuring X11 access from Docker..."
	@xhost +local:docker 2>/dev/null || true
	@echo "✓ X11 access configured"
	@echo
	@docker run --rm -it --name qgis_$(PLUGINNAME) \
		-v /tmp/.X11-unix:/tmp/.X11-unix:rw \
		-v $(HOME)/.Xauthority:$(HOME)/.Xauthority:rw \
		-v $(QGIS_DATA_DIR):/root/.local/share/QGIS \
		-v $(CURDIR):/root/.local/share/QGIS/QGIS3/profiles/default/python/plugins/$(PLUGIN_VOLUME_NAME) \
		-e DISPLAY=$(DISPLAY) \
		-e QT_X11_NO_MITSHM=1 \
		-e LIBGL_ALWAYS_SOFTWARE=1 \
		-e LANG=C.UTF-8 \
		-e LC_ALL=C.UTF-8 \
		-e QT_QPA_PLATFORM=xcb \
		qgis/qgis:$(QGIS_VERSION) bash

.PHONY: docker-info
docker-info:
	@echo
	@echo "=========================================="
	@echo "QGIS Development Container Configuration"
	@echo "=========================================="
	@echo "QGIS Version:        $(QGIS_VERSION)"
	@echo "Data Directory:      $(QGIS_DATA_DIR)"
	@echo "Plugin Name:         $(PLUGIN_VOLUME_NAME)"
	@echo "Project Path:        $(CURDIR)"
	@echo "Plugin Path (host):  $(CURDIR)"
	@echo "Plugin Path (container): /root/.local/share/QGIS/QGIS3/profiles/default/python/plugins/$(PLUGIN_VOLUME_NAME)"
	@echo
	@echo "Quick start:"
	@echo "  make docker-dev       # Start QGIS with live plugin"
	@echo "  make docker-bash      # Start bash shell for debugging"
	@echo "=========================================="
	@echo

.PHONY: docker-clean
docker-clean:
	@echo "Cleaning up QGIS development container data..."
	@rm -rf $(QGIS_DATA_DIR)
	@echo "Cleaned: $(QGIS_DATA_DIR)"

.PHONY: docker-dev-logs
docker-dev-logs:
	@echo
	@echo "🚀 Starting QGIS with live logs..."
	@echo
	@mkdir -p $(QGIS_DATA_DIR)
	@echo "🔐 Ensuring X11 access from Docker..."
	@xhost +local:docker 2>/dev/null || xhost +local: 2>/dev/null || true
	@echo "✓ X11 access configured"
	@echo
	@# Stop existing container if running
	@docker stop qgis_$(PLUGINNAME) 2>/dev/null || true
	@sleep 1
	@echo "📦 Starting container in background..."
	@docker run -d --rm --name qgis_$(PLUGINNAME) \
		-v /tmp/.X11-unix:/tmp/.X11-unix:rw \
		-v $(HOME)/.Xauthority:$(HOME)/.Xauthority:rw \
		-v $(QGIS_DATA_DIR):/root/.local/share/QGIS \
		-v $(CURDIR):/root/.local/share/QGIS/QGIS3/profiles/default/python/plugins/$(PLUGIN_VOLUME_NAME) \
		-e DISPLAY=$(DISPLAY) \
		-e QT_X11_NO_MITSHM=1 \
		-e LIBGL_ALWAYS_SOFTWARE=1 \
		-e LANG=C.UTF-8 \
		-e LC_ALL=C.UTF-8 \
		-e QT_QPA_PLATFORM=xcb \
		qgis/qgis:$(QGIS_VERSION) qgis
	@echo "✅ Container started: qgis_$(PLUGINNAME)"
	@echo ""
	@echo "📋 Streaming logs (Ctrl+C to stop)..."
	@echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
	@docker logs -f qgis_$(PLUGINNAME)

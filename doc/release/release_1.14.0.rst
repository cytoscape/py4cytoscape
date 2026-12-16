
py4cytoscape 1.14.0
-------------------
Release date: dd mmm yyyy

We're happy to announce the release of py4cytoscape 1.14.0!

py4cytoscape is a Python package that communicates with `Cytoscape <https://cytoscape.org>`_
via its `REST API <https://pubmed.ncbi.nlm.nih.gov/31477170/>`_, providing access to a set over 250 functions that
enable control of Cytoscape from within standalone and Notebook Python programming environments. It provides
nearly identical functionality to `RCy3 <https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6880260/>`_, an R package in
Bioconductor available to R programmers.

The themes for this release are:

* Maintenance and bug fixes

Release notes
~~~~~~~~~~~~~

* Adjusted source to comply with latest Pandas deprecations (e.g., Inplace parameter is being depreciated)
* Adjusted to work with Cytoscape 3.11.0
* Checked out on Python 3.15
* Fixed missing base_url= parameters in filters.py, layouts.py, network_selection.py, networks.py and style_defaults.py. Added test_base_url.py tests.


API Changes
-----------

Deprecations
------------


Contributors to this release
----------------------------

- Barry Demchak

Pull requests merged in this release
------------------------------------

- #xx by Barry Demchak


Issues closed in this release
-----------------------------------






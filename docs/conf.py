from tendril_sphinx import package_config

globals().update(package_config("tendril-utils-core"))
author = "Chintalagiri Shashank"
copyright = "2015–2027, Chintalagiri Shashank"

# EPUB readers do not need the website icon.
epub_exclude_files = ["search.html", "_static/favicon.ico"]
latex_elements = {"fontpkg": r"\usepackage{lmodern}"}

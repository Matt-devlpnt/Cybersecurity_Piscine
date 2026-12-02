#!/usr/bin/env python3

##########
# Import #
##########

from datetime import datetime

###########
# Program #
###########

def timestamp() -> str:
    return datetime.now().isoformat(sep=" ", timespec="milliseconds").replace(".", ",")

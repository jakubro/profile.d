#!/bin/bash
# Interactive shell entry point: system bashrc first, then profile.d.

if [ -f /etc/bashrc ]; then
  \. /etc/bashrc
fi

if [ -f ~/.profile.d/lib/src/bashrc ]; then
  \. ~/.profile.d/lib/src/bashrc
fi

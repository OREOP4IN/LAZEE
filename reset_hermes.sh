#!/bin/bash

echo "Cleaning up Hermes sessions..."
rm -rf ~/.hermes/sessions/*

echo "Deleting Hermes state database..."
rm -f ~/.hermes/state.db

echo "Starting Hermes gateway..."
./venv/bin/hermes gateway
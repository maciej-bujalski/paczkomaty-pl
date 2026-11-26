#!/usr/bin/env bash
# Wgrywa pliki do wydania na GitHubie z ponawianiem: GitHub czasem odrzuca pojedyncze wgranie
# (np. 25.11.2026), a wtedy caly codzienny przebieg konczyl sie bledem. Argumenty jak dla "gh release upload".
for proba in 1 2 3; do
  gh release upload "$@" && exit 0
  echo "wgrywanie nieudane (proba $proba), ponawiam za 30 s"
  sleep 30
done
exit 1

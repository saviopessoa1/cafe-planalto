#!/usr/bin/env bash

iniciar_container() {
    local nome=""
    local argumentos=("$@")

    while [ "$#" -gt 0 ]; do
        if [ "$1" = "--name" ]; then
            nome="$2"
            break
        fi
        shift
    done

    if [ -z "$nome" ]; then
        echo "Erro: nome do container nao informado."
        return 1
    fi

    if sudo docker container inspect "$nome" >/dev/null 2>&1; then
        if [ "$(sudo docker inspect -f '{{.State.Running}}' "$nome")" = "true" ]; then
            echo "$nome: ja esta funcionando."
        else
            sudo docker start "$nome"
        fi
    else
        sudo docker run "${argumentos[@]}"
    fi
}

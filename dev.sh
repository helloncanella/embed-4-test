#!/bin/bash

# Parse options: -w (watch mode), -c <container_name>, -i (interactive mode), -d (debug mode), -P (additional ports)
watch_mode=0
container_name="playground_api"
interactive_mode=0
debug_mode=0
additional_ports=""

while getopts "wic:dP:" opt; do
  case $opt in
    w)
      watch_mode=1
      ;;
    i)
      interactive_mode=1
      ;;
    c)
      container_name="$OPTARG"
      ;;
    d)
      debug_mode=1
      ;;
    P)
      additional_ports="$OPTARG"
      ;;
    *)
      echo "Usage: $0 [-w] [-i] [-d] [-c container_name] [-P port1:port1,port2:port2] script.py"
      exit 1
      ;;
  esac
done

shift $((OPTIND -1))

if [ $# -lt 1 ]; then
  echo "Usage: $0 [-w] [-i] [-d] [-c container_name] [-P port1:port1,port2:port2] script.py"
  exit 1
fi

script_to_run="$1"

# Parse additional port flags
additional_port_flags=""
if [ -n "$additional_ports" ]; then
  IFS=',' read -ra PORTS <<< "$additional_ports"
  for port in "${PORTS[@]}"; do
    additional_port_flags+=" -p $port"
  done
fi

if [ "$debug_mode" -eq 1 ]; then
  debug_port_flag="-p 5678:5678"
  debug_py_file="./start_debugger_and_run.py"

  echo "Running in DEBUG mode. Port 5678 will be exposed."

  if [ "$watch_mode" -eq 1 ]; then
    echo "DEBUG + WATCH: Running dog.py with debugger wrapper."
    command="python ./src/dog.py $debug_py_file $script_to_run"
  else
    echo "DEBUG: Running debugger wrapper."
    command="python $debug_py_file $script_to_run"
  fi
else
  debug_port_flag=""
  if [ "$watch_mode" -eq 1 ]; then
    echo "WATCH: Running dog.py."
    command="python ./src/dog.py $script_to_run"
  else
    echo "NORMAL: Running script directly."
    command="python $script_to_run"
  fi
fi

echo "Container name: $container_name"
echo "Command: $command"

docker kill "$container_name" 2>/dev/null || true
docker rm "$container_name" 2>/dev/null || true

# Add -it if interactive_mode is set
if [ "$interactive_mode" -eq 1 ]; then
  docker_run_flags="-it"
  echo "Running in INTERACTIVE mode."
else
  docker_run_flags=""
fi
#   --env MILVUS_URI=http://host.docker.internal:19530 \

workdir="/Users/helloncanella/project/365-chat/embed-4-experiment"
parent_dir=$(dirname "$workdir")


cmd="docker run \
  $docker_run_flags \
  --name \"$container_name\" \
  --rm \
  --env-file .env \
  -e PYTHONPATH=$workdir/src \
  -w $workdir \
  -v $workdir:$workdir \
  -v /tmp:/tmp \
  $debug_port_flag \
  $additional_port_flags \
  embed-4-experiment \
  bash -c \"$command\""

echo -e "\n\n$cmd\n\n"
eval $cmd

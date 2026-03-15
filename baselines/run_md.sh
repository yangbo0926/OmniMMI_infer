#!/bin/bash
#SBATCH --job-name=md
#SBATCH --partition=q-dyvm6xra
#SBATCH --account=research
#SBATCH --qos=lv0a
#SBATCH --time=6:00:00
#SBATCH --nodes=1
#SBATCH --gres=gpu:2
#SBATCH --output=./slurm_logs/md.out
#SBATCH --error=./slurm_logs/md.error.out

benchmark_name="md"
cache_dir="./cache_dir"
input_dir="/scratch/dyvm6xra/dyvm6xrauser36/stream_benchs_datasets/OmniMMI"
video_dir="${input_dir}"
questions_file="${input_dir}/multiturn_dependency_reasoning.json"
output_dir="../results"
num_tasks=8

gpu_list="${CUDA_VISIBLE_DEVICES:-0}"
IFS=',' read -ra GPULIST <<< "$gpu_list"

CHUNKS=${#GPULIST[@]}


# model_names=("MiniGPT4-Video" "VideoChatGPT" "VideoLLaVA" "VideoChat2" "LLaMA-VID" "PLLaVA" "LLaVA-NeXT-Video" "ShareGPT4Video" "LongVA" "PLLaVA-13B" "PLLaVA-34B" "LLaVA-NeXT-Video-34B")
# environments=("minigpt4_video" "video_chatgpt" "videollava" "videochat2" "llamavid" "pllava" "llavanext" "share4video" "llongva" "pllava" "pllava" "llavanext")

model_names=("qwen3vl-8b-online")
environments=("cjp_vllm")

for i in "${!model_names[@]}"; do
    model_name="${model_names[$i]}"
    environment="${environments[$i]}"
    source /home/dyvm6xra/dyvm6xrauser36/miniconda3/bin/activate
    # source ~/anaconda3/bin/activate
    conda activate "$environment"
    export PYTHONPATH="/home/dyvm6xra/dyvm6xrauser36/Projects/OmniMMI:$PYTHONPATH"
    # for IDX in $(seq 0 $((CHUNKS-1))); do
    # CUDA_VISIBLE_DEVICES=${GPULIST[$IDX]} python ../evaluations/inference.py \
    #     --model_name ${model_name} \
    #     --benchmark_name ${benchmark_name} \
    #     --cache_dir ${cache_dir} \
    #     --video_dir ${video_dir} \
    #     --questions_file ${questions_file} \
    #     --output_dir ${output_dir} \
    #     --num_chunks $CHUNKS \
    #     --chunk_idx $IDX &
    # done
    # wait
    
    output_file=${output_dir}/${benchmark_name}_${model_name}.jsonl

    python ../evaluations/inference.py \
        --model_name ${model_name} \
        --benchmark_name ${benchmark_name} \
        --cache_dir ${cache_dir} \
        --video_dir ${video_dir} \
        --questions_file ${questions_file} \
        --output_dir ${output_dir} \
        --num_chunks 1 \
        --chunk_idx 0
    
    # # Clear out the output file if it exists.
    # > "$output_file"
    # # Loop through the indices and concatenate each file.
    # for IDX in $(seq 0 $((CHUNKS-1))); do
    #     cat ${output_dir}/${benchmark_name}_${model_name}_${IDX}.json >> "$output_file"
    # done
    cp ${output_dir}/${benchmark_name}_${model_name}_0.json "$output_file"

    # python ../evaluations/evaluate.py \
    #     --model_name ${model_name} \
    #     --benchmark_name ${benchmark_name} \
    #     --pred_path ${output_file} \
    #     --output_dir ${output_dir} \
    #     --num_tasks ${num_tasks}
done

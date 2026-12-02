def wait_for_warmer(readings):
    answer = [0] * len(readings)
    stack = []
    for i, value in enumerate(readings):
        while stack and readings[stack[-1]] < value:
            j = stack.pop()
            answer[j] = i - j
        stack.append(i)
    return answer

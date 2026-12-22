def findMaxAverage( nums, k):
    """
    :type nums: List[int]
    :type k: int
    :rtype: float
    """
    max =0.0
    left = 0
    for i in range(len(nums)):
        right = left+k
        if right <= len(nums):
            if float(sum(nums[left:right])) / k > max:
                max = float(sum(nums[left:right])) / k
        left+=1
    return max


findMaxAverage([1,12,-5,-6,50,9],4)

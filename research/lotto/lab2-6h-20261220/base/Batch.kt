package com.habittracker.data.lotto
internal object LottoBatchCoverage {
    const val POLICY = "exact-three-of-six-batch-v1"
    const val TOTAL = 8_145_060
    private val combinations = Array(46) { IntArray(7) }.apply {
        for (n in indices) {
            this[n][0] = 1
            for (k in 1..minOf(6, n)) this[n][k] = this[n - 1][k - 1] + this[n - 1][k]
        }
    }

    fun mask(numbers: List<Int>): Long {
        require(numbers.size == 6 && numbers.all { it in 1..45 })
        return numbers.fold(0L) { bits, n -> bits or (1L shl (n - 1)) }.also { require(it.countOneBits() == 6) }
    }

    const val PORTFOLIO_POLICY = "twenty-pairwise-prize-overlap-v1"
    const val PORTFOLIO_SIZE = 20

    // 공통 번호 수별로 두 게임이 모두 본번호 3개 이상 맞히는 추첨 결과 수를 센다.
    private val commonPrizeOutcomes = IntArray(7) { shared ->
        var total = 0
        for (common in 0..shared) for (left in 0..(6 - shared)) for (right in 0..(6 - shared)) {
            val outside = 6 - common - left - right
            if (outside >= 0 && common + left >= 3 && common + right >= 3) {
                total += combinations[shared][common] * combinations[6 - shared][left] *
                    combinations[6 - shared][right] * combinations[33 + shared][outside]
            }
        }
        total
    }

    fun overlapCost(shared: Int): Int = commonPrizeOutcomes[shared] - commonPrizeOutcomes[0]
}

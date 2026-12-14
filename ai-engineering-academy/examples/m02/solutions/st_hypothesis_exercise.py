from scipy.stats import binomtest
n,a_only,b_only=64,8,13
p=binomtest(b_only,a_only+b_only,.5).pvalue
print(f"A_only={a_only} B_only={b_only} net_gain={b_only-a_only} exact_p={p:.4f}")
ci=binomtest(44,n).proportion_ci(method='wilson')
print(f"44_of_64_wilson={ci.low:.3f}..{ci.high:.3f}")

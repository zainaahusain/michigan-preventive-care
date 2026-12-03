1) For the estimation of the parallelizable fraction of my program simulate.py, the mean measured section timings from my run t_simulate were 217.144 seconds while the total is 219.702. The parallelizable fraction is 214.144/219.702 = 0.9884

2) To predict the speedup, we use ahmdahls law 1/((1-p) + p/s). For each core:
1: 1.0
2: 1.977
4: 3.865
8: 7.397
16: 13.621
32: 23.514
infinity: 85.9

The theoretical maximum is when the cores is at infinity which gives a 85.9x speedup

3) The overall performance that we actually got was  
Cores	Measured	Predicted
2	1.930		1.977	
4	3.718		3.865	
8	6.989		7.397	
16	12.929		13.621	
32	24.433		23.514	
(speedup curve in this branch)

4) The predicted speedups were higher than our measured speedups for 2-16 cores, but our measured speedup is higher for the 32-core. This could be explained by the time that it takes to start worker processes or that each chunk's results must be sent back to the main process. 
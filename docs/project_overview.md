Project Overview:
We have used a Monte Carlo approach to quantify the variability in the Michigan mean for general practice visits. For each of Michigan’s 83 counties, the CDC PLACE data provides both an estimated mean and 95% confidence interval. We modelled each county as a normal distribution, where the mean was the provided mean and the standard deviation was calculated from the provided interval. For each sample, one value is randomly selected for each county and then these are averaged to produce a single sample mean for the state. We took 100 million samples and so the variability in these sample means provides both the state mean and 95% interval. As each sample is independent, our code can be parallelised effectively. We partitioned the samples into 640 sections and created individual, seed initialised random number generators for each. This ensures that our results are reproducible regardless of the number of cores used. We executed our code using SLURM and analysed execution times for 1, 2, 4, 8, 16 and 32 cores (3 times for each). We also analysed the acceleration achieved and compared it against Amdahl’s Law.

Question 3:

Our program is primarily CPU-bound. Based on seff, we saw that the 1-core job used 99% of the time (3:38 out of 3:40 wall time), meaning it wasn’t really sitting idle. Instead it was spending most of the time doing calculations/generating random numbers.

With more cores, the main calculation sped up. The parallel part took 217 seconds on 1 core and 6.7 seconds on 32 cores, and the ideal is 217/32 = 6.8. If the program was memory-bound, the cores would have gotten in each other’s way, making it level off early. This wasn’t the case.

We saw that doing twice the work took twice as long:
Draws                      Time
50 mill                      111 s
100 mill                    217 s
200 mill                    430 s


For each value, the program generates a random number, so the work itself is mostly math operations. It doesn’t have to store a lot of data. Thus, data movement/memory wasn’t as prominent, and relatively memory use barely grew as we added cores (memory grew 2x while cores grew 32x). 


Question 4:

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

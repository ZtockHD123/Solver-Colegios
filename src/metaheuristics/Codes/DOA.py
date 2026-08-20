import numpy as np

# Dream Optimization Algorithm (DOA) Traducción codigo MATLAB
# https://doi.org/10.1016/j.cma.2024.117718
# https://github.com/xiaolang1999/Dream-Optimization-Algorithm-DOA-

def iterarDOA(maxIter, iter, dim, population, best, fo, lb, ub):
    #Parametros
    n_groups = 5
    u = 0.9 #Factor de decision estocastica
    alpha = 0.9 #Factor de transición

    population = np.array(population)
    best = np.array(best)
    new_population = np.copy(population)
    
    pop_size = population.shape[0]
    SELECT = np.arange(pop_size)

    #Precomputar factor coseno
    factor = (np.cos((iter + maxIter/10) * np.pi / maxIter) + 1)/2 if iter < int(alpha * maxIter) else (np.cos(iter * np.pi / maxIter) + 1)/2

    #Función auxiliar para manejar límites
    def apply_bounds(val, j, h):
        if val > ub[h] or val < lb[h]:
            if dim > 15:
                sel = np.random.choice(SELECT[SELECT != j])
                return new_population[sel][h]
            else:
                return np.random.rand() * (ub[h] - lb[h]) + lb[h]
        return val
    
    # Exploración
    if iter < int(alpha * maxIter):
        #Distribución grupos
        for m in range(n_groups):
            start_j = int(np.floor(m / n_groups * pop_size))
            end_j   = int(np.floor((m + 1) / n_groups * pop_size))

            #Mejor del grupo
            group_fitness = [fo(new_population[j])[1] for j in range(start_j, end_j)]
            best_idx = np.argmin(group_fitness)
            best_in_group = new_population[start_j + best_idx].copy()

            #Recorrido de individuos
            for j in range(start_j, end_j):
                new_population[j] = best_in_group.copy() #Memory Strategy
                k = np.random.randint(max(1, dim // (8*(m+1))), max(1, dim // (3*(m+1))) + 1) #Calculo dimensiones olvido
                indices = np.random.choice(dim, k, replace=False)
                
                if np.random.rand() < u:
                    for h in indices:
                        #Forgetting & Supplementation
                        delta = np.random.rand() * (ub[h] - lb[h]) + lb[h]
                        new_population[j][h] += delta * factor
                        new_population[j][h] = apply_bounds(new_population[j][h], j, h) # Check limites
                else:
                    for h in indices:
                        #Dream Sharing
                        sel = np.random.randint(pop_size)
                        new_population[j][h] = new_population[sel][h]
    # Explotación
    else:
        #Recorrido de individuos
        for j in range(pop_size):
            new_population[j] = best.copy() #Memory Strategy
            k = np.random.randint(2, max(2, dim // 3) + 1) #Calculo dimensiones olvido
            indices = np.random.choice(dim, k, replace=False)
            for h in indices:
                #Forgetting & Supplementation
                delta = np.random.rand() * (ub[h] - lb[h]) + lb[h]
                new_population[j][h] += delta * factor
                new_population[j][h] = apply_bounds(new_population[j][h], j, h) # Check limites

    return new_population
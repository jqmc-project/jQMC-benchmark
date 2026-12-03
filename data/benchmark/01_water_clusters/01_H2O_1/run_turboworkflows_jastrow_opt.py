#!/usr/bin/env python
# coding: utf-8

# python packages
import os, sys
import re
import pandas as pd
from ase import Atoms
from ase.io import write, read

# turboworkflows packages
from turboworkflows.workflow_encapsulated import Encapsulated_Workflow as eWorkflow
from turboworkflows.workflow_lanchers import Launcher, Variable
from turboworkflows.workflow_pyscf import PySCF_workflow 
from turboworkflows.workflow_trexio import TREXIO_convert_to_turboWF
from turboworkflows.workflow_vmcopt import VMCopt_workflow
from turboworkflows.workflow_vmc import VMC_workflow
from turboworkflows.workflow_lrdmc import LRDMC_workflow

# jastrow basis (GAMMES format)
jastrow_basis_dict={
    'H':
        """
        S  1
        1       1.873529  1.00000000
        S  1
        1       0.802465  1.00000000
        S  1
        1       0.147217  1.00000000
        """,
    'O':
        """
        S  1
        1       1.686633  1.00000000
        S  1
        1       0.237997  1.00000000
        S  1
        1       0.125346  1.00000000
        P  1
        1       1.331816  1.00000000
        D  1
        1       0.920000  1.00000000
        """,
    }

root_dir=os.getcwd()
cworkflows_list=[]

##################################################################
#   LDA based LRDMC (a->0)
##################################################################

#trexio
trexio_workflow = eWorkflow(
    label=f'trexio-workflow',
    dirname=os.path.join(root_dir, f'trexio-workflow'),
    input_files=[os.path.join(root_dir, 'trexio.h5')],
    workflow=TREXIO_convert_to_turboWF(
        trexio_filename='trexio.h5',
        twist_average=False,
        jastrow_1body=None,
        jastrow_2body='pade',
        jastrow_basis_dict=jastrow_basis_dict,
        jastrow_4body=True,
        max_occ_conv=1.0e-4,
        trexio_rerun=False,
    )
)

cworkflows_list.append(trexio_workflow)

#vmcopt
vmcopt_workflow = eWorkflow(
    label=f'vmcopt-workflow',
    dirname=os.path.join(root_dir, f'vmcopt-workflow'),
    input_files=[Variable(label=f'trexio-workflow', vtype='file', name='fort.10'),
                Variable(label=f'trexio-workflow', vtype='file', name='pseudo.dat')],
    workflow=VMCopt_workflow(
        ## job
        server_machine_name=os.environ['TURBOWORKFLOWS_SERVER'],  # the site's turboworkflows machine for this step
        queue_label=os.environ['TURBOWORKFLOWS_QUEUE'],
        mpi=True,
        version="stable",
        sleep_time=1800, # sec.
        ## vmcopt
        vmcopt_max_continuation=2,
        vmcopt_target_error_bar=1.0e-3,  # Ha
        vmcopt_trial_optsteps=50,
        vmcopt_trial_steps=50,
        vmcopt_production_optsteps=100,
        vmcopt_optwarmupsteps_ratio=0.8,
        vmcopt_bin_block=1,
        vmcopt_warmupblocks=0,
        vmcopt_optimizer="lr",
        vmcopt_learning_rate=0.15,
        vmcopt_regularization=0.001,
        vmcopt_onebody=True,
        vmcopt_twobody=True,
        vmcopt_det_mat=False,
        vmcopt_jas_mat=True,
        vmcopt_det_basis_exp=False,
        vmcopt_jas_basis_exp=False,
        vmcopt_det_basis_coeff=False,
        vmcopt_jas_basis_coeff=False,
        vmcopt_num_walkers = -1, # default -1 -> num of MPI process.
        vmcopt_twist_average=False,
        vmcopt_maxtime=84000,
    )
)

cworkflows_list.append(vmcopt_workflow)

#vmc
vmc_workflow = eWorkflow(
    label=f'vmc-workflow',
    dirname=os.path.join(root_dir, f'vmc-workflow'),
    input_files=[Variable(label=f'vmcopt-workflow', vtype='file', name='fort.10'),
                Variable(label=f'vmcopt-workflow', vtype='file', name='pseudo.dat')],
    workflow=VMC_workflow(
        ## job
        server_machine_name='genkai',
        queue_label='cores-120-mpi-120-omp-1-15m',
        mpi=True,
        version="stable",
        sleep_time=1800, # sec.
        ## vmc
        vmc_max_continuation=2,
        vmc_target_error_bar=1.0e-3, # Ha
        vmc_trial_steps= 200,
        vmc_bin_block = 10,
        vmc_warmupblocks = 5,
        vmc_num_walkers = -1,
        vmc_num_mcmc_per_measurement = 40,
        vmc_twist_average=False,
        vmc_force_calc_flag=False,
        vmc_maxtime=1800,
    )
)

cworkflows_list.append(vmc_workflow)

#lrdmc extrapolation
lrdmc_tmove_workflow = eWorkflow(
    label=f'lrdmc-tmove-workflow',
    dirname=os.path.join(root_dir, f'lrdmc-tmove-workflow'),
    input_files=[Variable(label=f'vmc-workflow', vtype='file', name='fort.10'),
                Variable(label=f'vmc-workflow', vtype='file', name='pseudo.dat')],
    workflow=LRDMC_workflow(
        ## job
        server_machine_name='genkai',
        queue_label='cores-120-mpi-120-omp-1-15m',
        mpi=True,
        version="stable",
        sleep_time=1800,  # sec.
        ## lrdmc
        lrdmc_max_continuation=2,
        lrdmc_target_error_bar=1.0e-3,  # Ha
        lrdmc_trial_steps=1000,
        lrdmc_bin_block=50,
        lrdmc_warmupblocks=5,
        lrdmc_correcting_factor=10,
        lrdmc_trial_etry=Variable(label=f'vmc-workflow', vtype='value', name='energy'),
        lrdmc_alat=-0.30,
        lrdmc_num_branching=40,
        lrdmc_nonlocalmoves='tmove',
        lrdmc_num_walkers=-1,  # default -1 -> num of MPI process.
        lrdmc_twist_average=False,
        lrdmc_force_calc_flag=False,
        lrdmc_maxtime=1800,
    )
)

cworkflows_list.append(lrdmc_tmove_workflow)

#lrdmc extrapolation
lrdmc_dlatmove_workflow = eWorkflow(
    label=f'lrdmc-dlatmove-workflow',
    dirname=os.path.join(root_dir, f'lrdmc-dlatmove-workflow'),
    input_files=[Variable(label=f'vmc-workflow', vtype='file', name='fort.10'),
                Variable(label=f'vmc-workflow', vtype='file', name='pseudo.dat')],
    workflow=LRDMC_workflow(
        ## job
        server_machine_name='genkai',
        queue_label='cores-120-mpi-120-omp-1-15m',
        mpi=True,
        version="stable",
        sleep_time=1800,  # sec.
        ## lrdmc
        lrdmc_max_continuation=2,
        lrdmc_target_error_bar=1.0e-3,  # Ha
        lrdmc_trial_steps=1000,
        lrdmc_bin_block=50,
        lrdmc_warmupblocks=5,
        lrdmc_correcting_factor=10,
        lrdmc_trial_etry=Variable(label=f'vmc-workflow', vtype='value', name='energy'),
        lrdmc_alat=-0.30,
        lrdmc_num_branching=40,
        lrdmc_nonlocalmoves='dlatm',
        lrdmc_num_walkers=-1,  # default -1 -> num of MPI process.
        lrdmc_twist_average=False,
        lrdmc_force_calc_flag=False,
        lrdmc_maxtime=1800,
    )
)

cworkflows_list.append(lrdmc_dlatmove_workflow)

# launch all runs
launcher=Launcher(cworkflows_list=cworkflows_list, dependency_graph_draw=False)
launcher.launch()

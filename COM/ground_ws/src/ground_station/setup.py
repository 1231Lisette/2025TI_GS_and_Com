from distutils.core import setup
from catkin_pkg.python_setup import generate_distutils_setup

# 生成配置 - 注意这里的路径变化
setup_args = generate_distutils_setup(
    packages=['ground_station'],  # 包名称
    package_dir={'': 'src'},      # 表示包的代码在 src 目录下
)

setup(** setup_args)

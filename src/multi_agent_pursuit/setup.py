from setuptools import find_packages, setup

package_name = 'multi_agent_pursuit'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='eyob',
    maintainer_email='eyob@todo.todo',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            "turtle_controller = multi_agent_pursuit.turtle_controller:main",
            "turtle_spawner = multi_agent_pursuit.turtle_spawner:main"
        ],
    },
)

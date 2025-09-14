drop database if exists trees
create database trees;
use trees;

create table cities (
    city_id int auto_increment primary key,
    city_name varchar(50),
    greater_metro varchar(50) not null,
    state char(50),
    unique (city_name, greater_metro, state)
);

create table tree_name (
    common_name varchar(100),
	scientific_name varchar(100) primary key,
    genus varchar(100),
    common_genus varchar(100)
);

create table trees (
    tree_id int auto_increment primary key,
    scientific_name varchar(100),
    city_id int not null,
    longitude decimal(9,6),
    latitude decimal(9, 6),
    address varchar(100),
    tree_condition varchar(100),
    height float,
    native varchar(30),
    unique (longitude, latitude),
    foreign key (city_id) references cities(city_id),
    foreign key (scientific_name) references tree_name (scientific_name)
);
